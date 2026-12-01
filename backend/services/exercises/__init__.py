from typing import Callable, Dict, Optional

from services.exercises.arm_circles import ArmCirclesAnalyzer, process_arm_circles_video
from services.exercises.cobra import CobraAnalyzer, process_cobra_video
from services.exercises.crunches import CrunchesAnalyzer, process_crunch_video
from services.exercises.jumping_jacks import JumpingJacksAnalyzer, process_jumping_jacks
from services.exercises.lunges import LungesAnalyzer, process_lunges_video
from services.exercises.mountain_climber import MountainClimbersAnalyzer, process_mountain_video
from services.exercises.plank import PlankAnalyzer, process_plank_video
from services.exercises.pose_utils import BaseExerciseAnalyzer
from services.exercises.pushups import PushupAnalyzer, process_pushup_video
from services.exercises.side_bends import SideBendsAnalyzer, process_side_bends_video
from services.exercises.side_plank import SidePlankAnalyzer, process_side_plank_video
from services.exercises.squats import SquatAnalyzer, process_squat_video
from services.exercises.standing_march import StandingMarchAnalyzer, process_standing_march

EXERCISE_PROCESSORS: Dict[str, dict] = {
    "Push-ups": {"fn": process_pushup_video, "analyzer": PushupAnalyzer, "metric_type": "reps"},
    "Squats": {"fn": process_squat_video, "analyzer": SquatAnalyzer, "metric_type": "reps"},
    "Jumping Jacks": {"fn": process_jumping_jacks, "analyzer": JumpingJacksAnalyzer, "metric_type": "reps"},
    "Lunges": {"fn": process_lunges_video, "analyzer": LungesAnalyzer, "metric_type": "reps"},
    "Mountain Climbers": {"fn": process_mountain_video, "analyzer": MountainClimbersAnalyzer, "metric_type": "reps"},
    "Standing March": {"fn": process_standing_march, "analyzer": StandingMarchAnalyzer, "metric_type": "reps"},
    "Arm Circles": {"fn": process_arm_circles_video, "analyzer": ArmCirclesAnalyzer, "metric_type": "reps"},
    "Standing Side Bends": {"fn": process_side_bends_video, "analyzer": SideBendsAnalyzer, "metric_type": "reps"},
    "Cobra Stretch": {"fn": process_cobra_video, "analyzer": CobraAnalyzer, "metric_type": "reps"},
    "Plank": {"fn": process_plank_video, "analyzer": PlankAnalyzer, "metric_type": "hold"},
    "Side Plank": {"fn": process_side_plank_video, "analyzer": SidePlankAnalyzer, "metric_type": "hold"},
    "Crunches": {"fn": process_crunch_video, "analyzer": CrunchesAnalyzer, "metric_type": "reps"},
}

_NORMALIZED_LOOKUP: Dict[str, str] = {
    name.lower().strip(): name for name in EXERCISE_PROCESSORS
}


def resolve_exercise_name(exercise_name: str) -> Optional[str]:
    """Return canonical supported exercise name if supported, else None."""
    if not exercise_name:
        return None
    return _NORMALIZED_LOOKUP.get(exercise_name.lower().strip())


def get_exercise_processor(exercise_name: str) -> Optional[Callable]:
    """Return video processor function for a canonical or case-insensitive exercise name."""
    canonical = resolve_exercise_name(exercise_name)
    if not canonical:
        return None
    return EXERCISE_PROCESSORS[canonical]["fn"]


def create_exercise_analyzer(exercise_name: str) -> Optional[BaseExerciseAnalyzer]:
    """Instantiate a stateful frame-by-frame analyzer for live or video exercise tracking."""
    canonical = resolve_exercise_name(exercise_name)
    if not canonical:
        return None
    return EXERCISE_PROCESSORS[canonical]["analyzer"]()


def get_exercise_metric_type(exercise_name: str) -> str:
    """Return 'hold' for posture-hold exercises and 'reps' for rep-based exercises."""
    canonical = resolve_exercise_name(exercise_name)
    if not canonical:
        return "reps"
    return EXERCISE_PROCESSORS[canonical]["metric_type"]
