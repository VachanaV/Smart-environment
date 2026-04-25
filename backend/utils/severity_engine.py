"""Severity and priority engine for environmental reports."""

HIGH_KEYWORDS = {
    "sewage", "drain", "lake", "pollution", "overflow", "smell",
    "toxic", "dead", "hospital", "school", "water", "chemical"
}

MEDIUM_KEYWORDS = {
    "garbage", "waste", "trash", "plastic", "dirty", "unclean",
    "dump", "litter"
}


def calculate_severity(
    ai_result: str,
    confidence: float,
    detected_count: int = 0,
    nearby_count: int = 0,
    description: str = "",
    issue_type: str = "",
    clutter_score: float = 0,
    text_score: float = 0
) -> dict:
    """
    Calculates severity dynamically.

    Inputs:
    - confidence: AI confidence from detector
    - detected_count: number of waste detections
    - nearby_count: reports nearby
    - clutter_score: visual messiness score
    - text_score: issue keyword score
    """

    if ai_result != "Garbage":
        return {
            "severity": "Low",
            "priority": "Low",
            "priority_score": 15,
            "recommendation": "Reject report because garbage was not detected",
            "estimated_time": "Not applicable",
            "map_marker_color": "green",
            "insight": "Image does not contain enough visual evidence of garbage.",
            "impact_score": 15
        }

    text = f"{description or ''} {issue_type or ''}".lower()

    score = 0

    # 1. AI confidence contribution
    score += min(confidence * 0.35, 35)

    # 2. Clutter / garbage spread contribution
    score += min(clutter_score * 0.35, 35)

    # 3. Object count contribution
    score += min(detected_count * 6, 24)

    # 4. Nearby reports contribution
    score += min(nearby_count * 7, 21)

    # 5. Text risk contribution
    score += min(text_score, 25)

    # 6. Important keyword boost
    if any(word in text for word in HIGH_KEYWORDS):
        score += 15
    elif any(word in text for word in MEDIUM_KEYWORDS):
        score += 7

    score = min(round(score, 2), 100)

    if score >= 75:
        severity = "High"
        priority = "Urgent"
        recommendation = "Send cleanup team immediately"
        estimated_time = "0-3 hours"
        map_marker_color = "red"
        insight = "Large or risky waste issue detected. Immediate action recommended."

    elif score >= 45:
        severity = "Medium"
        priority = "Normal"
        recommendation = "Schedule cleanup team in current shift"
        estimated_time = "6-12 hours"
        map_marker_color = "yellow"
        insight = "Moderate waste issue detected. Cleanup should be scheduled soon."

    else:
        severity = "Low"
        priority = "Low"
        recommendation = "Add to routine cleanup list"
        estimated_time = "24-48 hours"
        map_marker_color = "green"
        insight = "Small or limited waste issue detected."

    return {
        "severity": severity,
        "priority": priority,
        "priority_score": score,
        "recommendation": recommendation,
        "estimated_time": estimated_time,
        "map_marker_color": map_marker_color,
        "insight": insight,
        "impact_score": score
    }