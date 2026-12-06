VERIFIED = "verified"
CALCULATED = "calculated"
RESEARCH_SUPPORTED = "research_supported"
MODEL_SUGGESTION = "model_generated_suggestion"
ASSUMPTION = "assumption"
MISSING = "missing"
UNVERIFIED_CLAIM = "unverified_claim"
PROFESSIONALLY_APPROVED = "professionally_approved"
REQUIRES_PROFESSIONAL_VALIDATION = "requires_professional_validation"

ALL = {VERIFIED, CALCULATED, RESEARCH_SUPPORTED, MODEL_SUGGESTION, ASSUMPTION, MISSING, UNVERIFIED_CLAIM,
       PROFESSIONALLY_APPROVED, REQUIRES_PROFESSIONAL_VALIDATION}
CLIENT_SAFE = {VERIFIED, CALCULATED, RESEARCH_SUPPORTED, PROFESSIONALLY_APPROVED}


def is_client_safe(cls):
    return cls in CLIENT_SAFE


def approve(cls, approval_token):
    """Only a recorded human approval token upgrades an output to professionally_approved."""
    if cls not in ALL:
        raise ValueError("unknown evidence class: %s" % cls)
    return PROFESSIONALLY_APPROVED if approval_token and approval_token.strip() else cls
