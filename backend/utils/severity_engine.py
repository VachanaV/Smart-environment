"""Enhanced Severity and priority engine for environmental reports."""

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
    Improved severity calculation with stronger variation and realism.
    """

    # 🚫 If no garbage → always low
    if ai_result != "Garbage":
        return {
            "severity": "Low",
            "priority": "Low",
            "priority_score": 15,
            "recommendation": "Reject report because garbage was not detected",
            "estimated_time": "Not applicable",
            "map_marker_color": "green",
            "insight": "Image does not contain enough visual evidence of garbage.",
            "impact_score": 15,
            "severity_reason": "AI did not detect garbage"
        }

    text = f"{description or ''} {issue_type or ''}".lower()

    score = 0

    # 🔥 1. Confidence (0–50)
    score += min(confidence * 0.50, 50)

    # 🔥 2. Clutter (0–50) → strong influence for visual density
    score += min(clutter_score * 0.55, 50)

    # 🔥 3. Object count (0–35)
    score += min(detected_count * 9, 35)

    # 🔥 4. Nearby reports (0–30)
    score += min(nearby_count * 9, 30)

    # 🔥 5. Text risk (0–30)
    score += min(text_score * 1.15, 30)

    # 🔥 6. Keyword boost (very important)
    if any(word in text for word in HIGH_KEYWORDS):
        score += 20
    elif any(word in text for word in MEDIUM_KEYWORDS):
        score += 12

    # 🔥 7. Sensitivity boost for clearly risky cases.
    if confidence >= 55 and clutter_score >= 35:
        score += 10
    if detected_count >= 3:
        score += 8

    # Clamp final score
    score = min(round(score, 2), 100)

    # 🎯 Severity classification
    if score >= 60:
        severity = "High"
        priority = "Urgent"
        recommendation = "Send cleanup team immediately"
        estimated_time = "0–3 hours"
        map_marker_color = "red"
        insight = "Severe waste accumulation or hazardous condition detected."

    elif score >= 30:
        severity = "Medium"
        priority = "Normal"
        recommendation = "Schedule cleanup team soon"
        estimated_time = "6–12 hours"
        map_marker_color = "yellow"
        insight = "Moderate waste detected requiring timely cleanup."

    else:
        severity = "Low"
        priority = "Low"
        recommendation = "Add to routine cleanup list"
        estimated_time = "24–48 hours"
        map_marker_color = "green"
        insight = "Minor waste issue detected."

    return {
        "severity": severity,
        "priority": priority,
        "priority_score": score,
        "recommendation": recommendation,
        "estimated_time": estimated_time,
        "map_marker_color": map_marker_color,
        "insight": insight,
        "impact_score": score,
        "severity_reason": (
            f"confidence={confidence}, clutter={clutter_score}, "
            f"objects={detected_count}, nearby={nearby_count}, text={text_score}"
        )
    }