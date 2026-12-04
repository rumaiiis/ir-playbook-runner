"""Evidence chain of custody tracking for incident response runs."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Optional


@dataclass
class EvidenceItem:
    """A single piece of collected evidence."""

    evidence_id: str
    source_step: str
    description: str
    evidence_type: str  # file, log, screenshot, memory_dump, network_capture
    collected_at: datetime = field(default_factory=datetime.utcnow)
    collected_by: str = "ir-runner"
    sha256: str = ""
    file_path: Optional[str] = None
    metadata: dict[str, Any] = field(default_factory=dict)
    notes: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "evidence_id": self.evidence_id,
            "source_step": self.source_step,
            "description": self.description,
            "evidence_type": self.evidence_type,
            "collected_at": self.collected_at.isoformat(),
            "collected_by": self.collected_by,
            "sha256": self.sha256,
            "file_path": self.file_path,
            "metadata": self.metadata,
            "notes": self.notes,
        }


@dataclass
class CustodyTransfer:
    """Records a chain-of-custody transfer event."""

    evidence_id: str
    from_entity: str
    to_entity: str
    timestamp: datetime = field(default_factory=datetime.utcnow)
    reason: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "evidence_id": self.evidence_id,
            "from": self.from_entity,
            "to": self.to_entity,
            "timestamp": self.timestamp.isoformat(),
            "reason": self.reason,
        }


class EvidenceTracker:
    """Tracks evidence collection and chain of custody during a run."""

    def __init__(self) -> None:
        self._items: list[EvidenceItem] = []
        self._transfers: list[CustodyTransfer] = []
        self._counter = 0

    def collect(
        self,
        source_step: str,
        description: str,
        evidence_type: str = "log",
        content: str = "",
        file_path: Optional[str] = None,
        metadata: Optional[dict[str, Any]] = None,
    ) -> EvidenceItem:
        """Record a new evidence item."""
        self._counter += 1
        eid = f"EV-{self._counter:04d}"

        sha256 = ""
        if content:
            sha256 = hashlib.sha256(content.encode("utf-8")).hexdigest()
        elif file_path:
            p = Path(file_path)
            if p.exists():
                sha256 = hashlib.sha256(p.read_bytes()).hexdigest()

        item = EvidenceItem(
            evidence_id=eid,
            source_step=source_step,
            description=description,
            evidence_type=evidence_type,
            sha256=sha256,
            file_path=file_path,
            metadata=metadata or {},
        )
        self._items.append(item)

        self._transfers.append(CustodyTransfer(
            evidence_id=eid,
            from_entity=f"step:{source_step}",
            to_entity="evidence_locker",
            reason="initial collection",
        ))

        return item

    def transfer(
        self,
        evidence_id: str,
        from_entity: str,
        to_entity: str,
        reason: str = "",
    ) -> CustodyTransfer:
        """Record a custody transfer."""
        t = CustodyTransfer(
            evidence_id=evidence_id,
            from_entity=from_entity,
            to_entity=to_entity,
            reason=reason,
        )
        self._transfers.append(t)
        return t

    @property
    def items(self) -> list[EvidenceItem]:
        return list(self._items)

    @property
    def transfers(self) -> list[CustodyTransfer]:
        return list(self._transfers)

    def chain_for(self, evidence_id: str) -> list[CustodyTransfer]:
        """Get the full custody chain for an evidence item."""
        return [t for t in self._transfers if t.evidence_id == evidence_id]

    def export_json(self, output_path: Path) -> Path:
        """Write evidence manifest and custody chain to JSON."""
        output_path.parent.mkdir(parents=True, exist_ok=True)
        data = {
            "evidence_items": [item.to_dict() for item in self._items],
            "custody_chain": [t.to_dict() for t in self._transfers],
            "exported_at": datetime.utcnow().isoformat(),
            "total_items": len(self._items),
        }
        output_path.write_text(json.dumps(data, indent=2), encoding="utf-8")
        return output_path

    def summary_text(self) -> str:
        """Return a concise text summary for terminal output."""
        if not self._items:
            return "No evidence collected."

        lines = [
            f"Evidence collected: {len(self._items)} items",
            f"Custody transfers: {len(self._transfers)}",
            "",
        ]
        for item in self._items:
            hash_short = item.sha256[:12] + "..." if item.sha256 else "n/a"
            lines.append(
                f"  {item.evidence_id} [{item.evidence_type}] "
                f"{item.description} (sha256: {hash_short})"
            )
        return "\n".join(lines)
