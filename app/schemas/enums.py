from enum import Enum


class SpecimenType(str, Enum):
    """
    Provisional specimen classifications.

    These values are awaiting reconciliation with the
    SpecimenChain Technical Reference v1.4 specification.
    """

    BLOOD = "blood"
    URINE = "urine"
    SALIVA = "saliva"
    TISSUE = "tissue"
    SWAB = "swab"
    OTHER = "other"


class SpecimenState(str, Enum):
    """
    Provisional specimen lifecycle states.
    """

    REGISTERED = "REGISTERED"
    IN_TRANSIT = "IN_TRANSIT"
    RECEIVED = "RECEIVED"
    PROCESSING = "PROCESSING"
    COMPLETED = "COMPLETED"


class FacilityType(str, Enum):
    """Operational category for a facility within an organisation."""

    COLLECTION = "COLLECTION"
    LAB = "LAB"
    BOTH = "BOTH"


class RoleName(str, Enum):
    """Operational roles defined in the SpecimenChain access model."""

    COLLECTOR = "COLLECTOR"
    CUSTODIAN = "CUSTODIAN"
    LABORATORY_OPERATOR = "LABORATORY_OPERATOR"
