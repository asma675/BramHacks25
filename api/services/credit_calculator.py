from typing import Dict
from models.suitability import ProjectType


class CreditCalculator:
    """Calculate carbon credit estimates for offset projects"""

    # Default factors by project type
    DEFAULTS = {
        "reforestation": {"seq_factor": 0.8, "permanence": 0.95, "survival": 0.85},
        "wetland": {"seq_factor": 0.75, "permanence": 0.98, "survival": 0.9},
        "grassland": {"seq_factor": 0.65, "permanence": 0.92, "survival": 0.88},
    }

    def calculate_credits(
        self,
        area_ha: float,
        project_type: ProjectType,
        seq_factor: float = None,
        permanence: float = None,
        survival: float = None,
    ) -> Dict[str, float]:
        """
        Calculate carbon credits per year
        
        Formula: Credits = Area × SeqFactor × Permanence × Survival
        
        Returns low, mid, high estimates
        """
        defaults = self.DEFAULTS[project_type]

        # Use provided values or defaults
        seq = seq_factor if seq_factor is not None else defaults["seq_factor"]
        perm = permanence if permanence is not None else defaults["permanence"]
        surv = survival if survival is not None else defaults["survival"]

        # Base calculation (mid estimate)
        base_credits = area_ha * seq * perm * surv * 100  # 100 tCO2e/ha baseline

        # Add uncertainty range (±20%)
        return {
            "low": base_credits * 0.8,
            "mid": base_credits,
            "high": base_credits * 1.2,
        }

    def get_protocol_citation(self, project_type: ProjectType) -> str:
        """Get protocol reference for project type"""
        citations = {
            "reforestation": "Canada Afforestation Protocol v2.1, Section 5.2",
            "wetland": "Canada Wetland Restoration Protocol v1.3, Section 4.1",
            "grassland": "Canada Grassland Conservation Protocol v1.0, Section 3.5",
        }
        return citations.get(project_type, "Unknown protocol")

