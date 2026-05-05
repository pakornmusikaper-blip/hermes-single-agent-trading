"""
Persona Manager - จัดการบทบาทและ Workspace
"""

import json
import os
from pathlib import Path
from typing import Dict, Any, List, Optional
from datetime import datetime
import logging

from .persona_definitions import (
    PERSONA_DEFINITIONS,
    PERSONA_REGISTRY,
    WORKFLOW_ORDER,
    PersonaType,
    BASE_SYSTEM_PROMPT
)

logger = logging.getLogger(__name__)


class PersonaManager:
    """
    Persona Manager - จัดการบทบาททั้ง 9 และ Workspace ของแต่ละบทบาท

    ความสามารถ:
    - โหลด/บันทึก Persona definitions
    - จัดการ Workspace แยกสำหรับแต่ละบทบาท
    - ติดตามผลลัพธ์จากแต่ละบทบาท
    - จัดการ Workflow
    """

    def __init__(
        self,
        persona_dir: str = "personas",
        workspace_dir: str = "workspaces",
        auto_create_workspaces: bool = True
    ):
        """
        Initialize Persona Manager

        Args:
            persona_dir: Directory containing persona JSON files
            workspace_dir: Base directory for workspaces
            auto_create_workspaces: Auto-create workspace directories
        """
        self.persona_dir = Path(persona_dir)
        self.workspace_dir = Path(workspace_dir)
        self.auto_create_workspaces = auto_create_workspaces

        # Load personas
        self.personas: Dict[str, Dict[str, Any]] = {}
        self._load_personas()

        # Ensure workspace directories exist
        if auto_create_workspaces:
            self._setup_workspaces()

        # Session tracking
        self.session_id = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.analysis_results: Dict[str, Any] = {}

    def _load_personas(self) -> None:
        """Load personas from definitions and JSON files"""
        # Load from definitions first
        self.personas = PERSONA_DEFINITIONS.copy()

        # Override with JSON files if they exist
        if self.persona_dir.exists():
            for persona_file in self.persona_dir.glob("*.json"):
                try:
                    with open(persona_file, "r", encoding="utf-8") as f:
                        custom_persona = json.load(f)
                        persona_key = persona_file.stem
                        if persona_key in self.personas:
                            self.personas[persona_key].update(custom_persona)
                        else:
                            self.personas[persona_key] = custom_persona
                        logger.info(f"Loaded custom persona: {persona_key}")
                except Exception as e:
                    logger.error(f"Failed to load persona {persona_file}: {e}")

        logger.info(f"Loaded {len(self.personas)} personas")

    def _setup_workspaces(self) -> None:
        """Create workspace directories for all personas"""
        for persona_key, persona in self.personas.items():
            workspace = persona.get("workspace", f"workspaces/{persona_key}")
            workspace_path = Path(workspace)
            workspace_path.mkdir(parents=True, exist_ok=True)

            # Create subdirectories
            (workspace_path / "reports").mkdir(exist_ok=True)
            (workspace_path / "cache").mkdir(exist_ok=True)
            (workspace_path / "exports").mkdir(exist_ok=True)

            logger.info(f"Workspace ready: {workspace_path}")

    def get_persona(self, persona_key: str) -> Optional[Dict[str, Any]]:
        """
        Get persona by key

        Args:
            persona_key: Persona key (e.g., "fundamentals_analyst")

        Returns:
            Persona definition or None
        """
        return self.personas.get(persona_key)

    def get_persona_by_type(self, persona_type: PersonaType) -> Optional[Dict[str, Any]]:
        """Get persona by type enum"""
        return self.personas.get(persona_type.value)

    def get_all_personas(self) -> Dict[str, Dict[str, Any]]:
        """Get all personas"""
        return self.personas.copy()

    def get_workspace(self, persona_key: str) -> Path:
        """
        Get workspace path for persona

        Args:
            persona_key: Persona key

        Returns:
            Path to workspace directory
        """
        persona = self.get_persona(persona_key)
        if not persona:
            raise ValueError(f"Unknown persona: {persona_key}")

        workspace = persona.get("workspace", f"workspaces/{persona_key}")
        return Path(workspace)

    def save_result(
        self,
        persona_key: str,
        result: Dict[str, Any],
        filename: Optional[str] = None
    ) -> Path:
        """
        Save analysis result to persona's workspace

        Args:
            persona_key: Persona key
            result: Analysis result to save
            filename: Optional filename (auto-generated if not provided)

        Returns:
            Path to saved file
        """
        workspace = self.get_workspace(persona_key)

        # Auto-generate filename
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"report_{timestamp}.json"

        # Add metadata
        result["_meta"] = {
            "persona": persona_key,
            "session_id": self.session_id,
            "timestamp": datetime.now().isoformat()
        }

        file_path = workspace / "reports" / filename
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(result, f, indent=2, ensure_ascii=False)

        logger.info(f"Saved result: {file_path}")
        return file_path

    def load_result(
        self,
        persona_key: str,
        filename: str
    ) -> Dict[str, Any]:
        """
        Load analysis result from persona's workspace

        Args:
            persona_key: Persona key
            filename: Filename to load

        Returns:
            Analysis result
        """
        workspace = self.get_workspace(persona_key)
        file_path = workspace / "reports" / filename

        if not file_path.exists():
            raise FileNotFoundError(f"Result file not found: {file_path}")

        with open(file_path, "r", encoding="utf-8") as f:
            return json.load(f)

    def get_latest_results(
        self,
        ticker: Optional[str] = None,
        limit: int = 5
    ) -> Dict[str, List[Dict[str, Any]]]:
        """
        Get latest analysis results for all personas

        Args:
            ticker: Filter by ticker (optional)
            limit: Maximum results per persona

        Returns:
            Dict mapping persona_key to list of results
        """
        results = {}

        for persona_key in self.personas.keys():
            workspace = self.get_workspace(persona_key)
            reports_dir = workspace / "reports"

            if not reports_dir.exists():
                results[persona_key] = []
                continue

            # Get recent reports
            report_files = sorted(
                reports_dir.glob("report_*.json"),
                key=lambda p: p.stat().st_mtime,
                reverse=True
            )[:limit]

            persona_results = []
            for file in report_files:
                try:
                    with open(file, "r", encoding="utf-8") as f:
                        data = json.load(f)
                        if ticker and data.get("ticker") != ticker:
                            continue
                        persona_results.append(data)
                except Exception as e:
                    logger.error(f"Error loading {file}: {e}")

            results[persona_key] = persona_results

        return results

    def get_workflow_order(self) -> List[PersonaType]:
        """Get workflow execution order"""
        return WORKFLOW_ORDER.copy()

    def get_persona_chain(
        self,
        from_persona: str,
        to_persona: str
    ) -> List[str]:
        """
        Get chain of personas between two points

        Args:
            from_persona: Starting persona
            to_persona: Ending persona

        Returns:
            List of persona keys in order
        """
        workflow = self.get_workflow_order()
        workflow_keys = [p.value for p in workflow]

        if from_persona not in workflow_keys or to_persona not in workflow_keys:
            raise ValueError("Invalid persona in chain")

        from_idx = workflow_keys.index(from_persona)
        to_idx = workflow_keys.index(to_persona)

        return workflow_keys[from_idx:to_idx + 1]

    def aggregate_results(
        self,
        ticker: str,
        personas: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Aggregate analysis results from multiple personas

        Args:
            ticker: Ticker symbol
            personas: List of persona keys (all if not specified)

        Returns:
            Aggregated results
        """
        if personas is None:
            personas = list(self.personas.keys())

        aggregated = {
            "ticker": ticker,
            "session_id": self.session_id,
            "timestamp": datetime.now().isoformat(),
            "personas": {},
            "summary": {}
        }

        for persona_key in personas:
            latest = self.get_latest_results(ticker=ticker, limit=1).get(persona_key, [])
            if latest:
                aggregated["personas"][persona_key] = latest[0]

        return aggregated

    def export_session(
        self,
        output_dir: Optional[str] = None
    ) -> Path:
        """
        Export entire session results

        Args:
            output_dir: Output directory (creates in workspace if not specified)

        Returns:
            Path to exported directory
        """
        if not output_dir:
            output_dir = self.workspace_dir / f"session_export_{self.session_id}"
        else:
            output_dir = Path(output_dir)

        output_dir.mkdir(parents=True, exist_ok=True)

        # Export all results
        for persona_key, persona in self.personas.items():
            workspace = Path(persona.get("workspace", f"workspaces/{persona_key}"))
            reports_dir = workspace / "reports"

            if reports_dir.exists():
                # Copy reports
                dest_dir = output_dir / persona_key
                dest_dir.mkdir(exist_ok=True)

                for report_file in reports_dir.glob("*.json"):
                    import shutil
                    shutil.copy2(report_file, dest_dir)

        # Export metadata
        metadata = {
            "session_id": self.session_id,
            "exported_at": datetime.now().isoformat(),
            "personas": list(self.personas.keys()),
            "workflow_order": [p.value for p in WORKFLOW_ORDER]
        }

        with open(output_dir / "session_metadata.json", "w", encoding="utf-8") as f:
            json.dump(metadata, f, indent=2)

        logger.info(f"Session exported to: {output_dir}")
        return output_dir

    def clear_cache(self, persona_key: Optional[str] = None) -> None:
        """
        Clear cached results

        Args:
            persona_key: Clear cache for specific persona (all if not specified)
        """
        if persona_key:
            workspace = self.get_workspace(persona_key)
            cache_dir = workspace / "cache"
            if cache_dir.exists():
                for file in cache_dir.glob("*"):
                    file.unlink()
                logger.info(f"Cleared cache: {cache_dir}")
        else:
            for key in self.personas.keys():
                self.clear_cache(key)

    def get_status(self) -> Dict[str, Any]:
        """Get current status of all personas and workspaces"""
        status = {
            "session_id": self.session_id,
            "personas_count": len(self.personas),
            "personas": {}
        }

        for key, persona in self.personas.items():
            workspace = Path(persona.get("workspace", f"workspaces/{key}"))
            reports_dir = workspace / "reports"

            status["personas"][key] = {
                "name": persona.get("name"),
                "workspace": str(workspace),
                "reports_count": len(list(reports_dir.glob("*.json"))) if reports_dir.exists() else 0,
                "icon": persona.get("icon", "?"),
                "color": persona.get("color", "#888888")
            }

        return status


# Convenience functions
def create_persona_manager(**kwargs) -> PersonaManager:
    """Create and return a new PersonaManager instance"""
    return PersonaManager(**kwargs)
