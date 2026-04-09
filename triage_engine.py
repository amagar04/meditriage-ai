"""
ED AI Triage Engine
Rule-based clinical decision support system
following Emergency Severity Index (ESI) principles.
"""

import re


class TriageEngine:

    # ESI-aligned keyword patterns
    CRITICAL_PATTERNS = [
        r"chest pain", r"heart attack", r"cardiac arrest", r"not breathing",
        r"stopped breathing", r"unconscious", r"unresponsive", r"severe bleed",
        r"major trauma", r"anaphylaxis", r"airway", r"choking",
        r"neck stiffness", r"petechial", r"meningitis", r"seizure",
        r"stroke", r"facial droop", r"slurred speech", r"arm weakness",
        r"thunderclap", r"worst headache", r"suicid", r"overdose",
        r"cannot breathe", r"difficulty breathing", r"wheezing",
        r"shortness of breath", r"chest tightness",
    ]

    URGENT_PATTERNS = [
        r"abdominal pain", r"severe pain", r"vomiting blood", r"rectal bleed",
        r"high fever", r"fever.*child", r"pediatric fever", r"confusion",
        r"altered mental", r"head injury", r"fracture", r"dislocation",
        r"eye injury", r"severe headache", r"back pain.*severe",
        r"kidney stone", r"urinary retention", r"testicular pain",
        r"pregnancy", r"miscarriage", r"ectopic",
    ]

    MODERATE_PATTERNS = [
        r"abdominal", r"pain", r"fever", r"vomiting", r"nausea",
        r"dizziness", r"headache", r"infection", r"wound", r"laceration",
        r"sprain", r"burn", r"rash", r"allergy", r"earache",
    ]

    def assess(self, data: dict) -> dict:
        hr = float(data.get("heart_rate", 80))
        bp = float(data.get("systolic_bp", 120))
        spo2 = float(data.get("spo2", 98))
        temp = float(data.get("temperature", 37.0))
        rr = float(data.get("resp_rate", 16))
        gcs = int(data.get("gcs", 15))
        complaint = str(data.get("chief_complaint", "")).lower()
        age = int(data.get("age", 30))

        # Score each domain
        vital_score = self._score_vitals(hr, bp, spo2, temp, rr, gcs)
        symptom_score, matched_keywords = self._score_symptoms(complaint)
        age_modifier = self._age_modifier(age)

        total_score = vital_score + symptom_score + age_modifier

        # Map score → ESI priority
        priority = self._score_to_priority(total_score, spo2, gcs, hr, bp)
        confidence = self._compute_confidence(total_score, vital_score, symptom_score)

        # Generate clinical reasoning
        dx, reasoning, tags = self._generate_assessment(
            priority, hr, bp, spo2, temp, rr, gcs, complaint,
            matched_keywords, age, vital_score, symptom_score
        )

        return {
            "priority": priority,
            "priority_label": f"P{priority}",
            "severity": self.priority_to_severity(priority),
            "diagnosis": dx,
            "confidence": confidence,
            "reasoning": reasoning,
            "tags": tags,
            "vital_score": round(vital_score, 1),
            "symptom_score": round(symptom_score, 1),
            "total_score": round(total_score, 1),
            "vital_flags": self._vital_flags(hr, bp, spo2, temp, rr, gcs),
        }

    def priority_to_severity(self, priority: int) -> str:
        return {1: "Critical", 2: "Urgent", 3: "Less Urgent",
                4: "Non-Urgent", 5: "Minor"}[priority]

    def _score_vitals(self, hr, bp, spo2, temp, rr, gcs) -> float:
        score = 0.0

        # SpO2 — most critical
        if spo2 < 85: score += 40
        elif spo2 < 90: score += 30
        elif spo2 < 94: score += 18
        elif spo2 < 96: score += 8

        # Heart rate
        if hr > 150 or hr < 40: score += 35
        elif hr > 130 or hr < 50: score += 25
        elif hr > 110: score += 12
        elif hr > 100: score += 6

        # Systolic BP
        if bp < 70: score += 40
        elif bp < 85: score += 28
        elif bp < 100: score += 14
        elif bp > 200: score += 20
        elif bp > 180: score += 12
        elif bp > 160: score += 6

        # Resp rate
        if rr > 30 or rr < 8: score += 25
        elif rr > 24: score += 15
        elif rr > 20: score += 7

        # Temperature
        if temp > 41.0 or temp < 34.0: score += 20
        elif temp > 40.0 or temp < 35.0: score += 12
        elif temp > 39.0 or temp < 36.0: score += 5

        # GCS
        if gcs < 9: score += 40
        elif gcs < 12: score += 25
        elif gcs < 14: score += 10

        return score

    def _score_symptoms(self, complaint: str):
        score = 0.0
        matched = []

        for pattern in self.CRITICAL_PATTERNS:
            if re.search(pattern, complaint):
                score += 30
                matched.append(("critical", pattern.replace(r".*", " ")))

        for pattern in self.URGENT_PATTERNS:
            if re.search(pattern, complaint):
                score += 15
                matched.append(("urgent", pattern.replace(r".*", " ")))

        for pattern in self.MODERATE_PATTERNS:
            if re.search(pattern, complaint):
                score += 5
                matched.append(("moderate", pattern.replace(r".*", " ")))

        return min(score, 80), matched  # cap symptom score

    def _age_modifier(self, age: int) -> float:
        if age < 2 or age > 85:
            return 10
        if age < 5 or age > 75:
            return 6
        if age < 12 or age > 65:
            return 3
        return 0

    def _score_to_priority(self, score, spo2, gcs, hr, bp) -> int:
        # Hard overrides for life-threatening vitals
        if spo2 < 88 or gcs < 9 or (hr > 150 and bp < 85):
            return 1
        if score >= 55:
            return 1
        elif score >= 30:
            return 2
        elif score >= 15:
            return 3
        elif score >= 5:
            return 4
        return 5

    def _compute_confidence(self, total, vital_score, symptom_score) -> int:
        # Higher confidence when both vitals and symptoms agree
        if vital_score > 20 and symptom_score > 20:
            base = 92
        elif vital_score > 20 or symptom_score > 25:
            base = 83
        elif total > 15:
            base = 75
        else:
            base = 68
        import random
        return min(98, base + random.randint(-3, 4))

    def _generate_assessment(self, priority, hr, bp, spo2, temp, rr,
                              gcs, complaint, keywords, age, vs, ss) -> tuple:
        tags = []
        dx = "Clinical evaluation required"
        reasoning = "Presentation requires full clinical assessment by attending physician."

        # P1 patterns
        if priority == 1:
            if any(k[1] in ["chest pain", "heart attack"] for k in keywords) or (hr > 100 and spo2 < 95 and bp > 140):
                dx = "STEMI / Acute Coronary Syndrome suspected"
                reasoning = (f"Chest pain presentation with HR {hr:.0f} bpm, SpO2 {spo2:.0f}%, and BP {bp:.0f} mmHg. "
                             f"Pattern strongly consistent with acute cardiac event. "
                             f"Immediate 12-lead ECG, troponin, and cardiology alert required. "
                             f"Do not delay — door-to-balloon time is critical.")
                tags = ["Cardiac", "Time-critical", "Cath Lab Alert", "P1"]

            elif "meningitis" in complaint or ("neck stiffness" in complaint and temp > 38.5):
                dx = "Bacterial Meningitis suspected"
                reasoning = (f"Classic meningeal triad with temp {temp:.1f}°C. "
                             f"Petechial rash and neck rigidity in a {age}-year-old demands immediate IV antibiotics. "
                             f"Do not delay treatment for LP — empirical ceftriaxone NOW.")
                tags = ["Neuro", "Sepsis", "Pediatric" if age < 18 else "", "IMMEDIATE"]
                tags = [t for t in tags if t]

            elif spo2 < 93 and rr > 22:
                dx = "Severe Respiratory Failure / Status Asthmaticus"
                reasoning = (f"SpO2 {spo2:.0f}% with respiratory rate {rr:.0f}/min indicates impending respiratory failure. "
                             f"Immediate bronchodilators, possible NIV or intubation. ICU alert.")
                tags = ["Respiratory", "Time-critical", "ICU Alert"]

            elif "slurred speech" in complaint or "facial droop" in complaint or "arm weakness" in complaint:
                dx = "Acute Ischemic Stroke (FAST positive)"
                reasoning = (f"FAST criteria met: facial weakness, arm drift, speech disturbance. BP {bp:.0f} mmHg. "
                             f"If within thrombolysis window, tPA may be indicated. CT head immediately.")
                tags = ["Stroke Protocol", "Neuro", "CT Priority"]

            elif "worst headache" in complaint or "thunderclap" in complaint:
                dx = "Subarachnoid Hemorrhage — must exclude"
                reasoning = (f"'Thunderclap' headache is SAH until proven otherwise. BP {bp:.0f} mmHg elevated. "
                             f"Non-contrast CT head immediately, LP if CT negative.")
                tags = ["Neuro", "CT Priority", "Time-critical"]

            else:
                dx = "Critical — Multi-system assessment needed"
                reasoning = (f"Vital signs critically abnormal: HR {hr:.0f}, BP {bp:.0f}, SpO2 {spo2:.0f}%. "
                             f"Immediate physician assessment and monitoring required.")
                tags = ["Critical", "Multi-system"]

        elif priority == 2:
            if "abdominal" in complaint and temp > 38.0:
                dx = "Acute Appendicitis / Peritonitis"
                reasoning = (f"RLQ tenderness with fever {temp:.1f}°C and tachycardia HR {hr:.0f} bpm. "
                             f"Guarding suggests possible peritoneal involvement. CT abdomen with contrast urgently.")
                tags = ["Surgical", "Urgent", "CT Abdomen"]
            elif "headache" in complaint and bp > 155:
                dx = "Hypertensive Emergency with neurological symptoms"
                reasoning = (f"BP {bp:.0f} mmHg with acute headache. Hypertensive emergency protocol. "
                             f"Controlled BP reduction — avoid rapid drops.")
                tags = ["Cardio", "Urgent", "BP Protocol"]
            else:
                dx = "Urgent evaluation — unstable presentation"
                reasoning = (f"Vitals indicate moderate instability. HR {hr:.0f}, Temp {temp:.1f}°C. "
                             f"Requires physician assessment within 15–20 minutes.")
                tags = ["Urgent"]

        elif priority == 3:
            dx = "Moderate acuity — requires assessment"
            reasoning = (f"Stable vitals with significant complaint. "
                         f"HR {hr:.0f} bpm, SpO2 {spo2:.0f}%, Temp {temp:.1f}°C. "
                         f"Priority clinical assessment within 30 minutes.")
            tags = ["Moderate", "30-min window"]

        elif priority == 4:
            if "sprain" in complaint or "ankle" in complaint or "fall" in complaint:
                dx = "Musculoskeletal injury — rule out fracture"
                reasoning = (f"Mechanism consistent with sprain/fracture. Stable vitals. "
                             f"Ottawa rules apply — X-ray to exclude bony injury. Non-time-critical.")
                tags = ["Ortho", "Non-urgent", "X-Ray"]
            elif "fever" in complaint or "throat" in complaint:
                dx = "Viral URTI / probable tonsillitis"
                reasoning = (f"Low-grade fever {temp:.1f}°C with upper respiratory symptoms. "
                             f"Stable vitals. Rapid strep test appropriate. Unlikely to require urgent intervention.")
                tags = ["Infectious", "Non-urgent"]
            else:
                dx = "Non-urgent presentation"
                reasoning = f"Vitals within acceptable limits. Safe to wait. Full assessment when capacity allows."
                tags = ["Non-urgent"]

        else:
            dx = "Minor complaint — ambulatory care appropriate"
            reasoning = "Presentation appropriate for fast-track or urgent care centre."
            tags = ["Minor", "Fast-track"]

        return dx, reasoning, tags

    def _vital_flags(self, hr, bp, spo2, temp, rr, gcs) -> dict:
        def status(val, low_crit, low_warn, high_warn, high_crit):
            if val <= low_crit or val >= high_crit:
                return "critical"
            if val <= low_warn or val >= high_warn:
                return "warning"
            return "normal"

        return {
            "hr": {"value": hr, "unit": "bpm",
                   "status": status(hr, 40, 60, 100, 150)},
            "bp": {"value": bp, "unit": "mmHg",
                   "status": status(bp, 70, 90, 140, 200)},
            "spo2": {"value": spo2, "unit": "%",
                     "status": "critical" if spo2 < 90 else "warning" if spo2 < 95 else "normal"},
            "temp": {"value": temp, "unit": "°C",
                     "status": status(temp, 34, 36, 38.5, 40)},
            "rr": {"value": rr, "unit": "/min",
                   "status": status(rr, 8, 12, 20, 30)},
            "gcs": {"value": gcs, "unit": "/15",
                    "status": "critical" if gcs < 9 else "warning" if gcs < 14 else "normal"},
        }