from .prompts import EXECUTIVE_REPORT


class PromptManager:

    @staticmethod
    def executive_report(
        report,
    ):
        website = str(report.target.url) if (report.target and report.target.url) else "Unknown"
        
        # Calculate overall score and missing features dynamically from the report model
        if report.competitors:
            overall_score = round(sum(c.overall_score for c in report.competitors) / len(report.competitors), 2)
            missing_features = []
            for c in report.competitors:
                missing_features.extend(c.missing_features)
            features_str = "\n".join(sorted(set(missing_features)))
        else:
            overall_score = 0.0
            features_str = ""

        return EXECUTIVE_REPORT.format(
            website=website,
            score=overall_score,
            strengths="\n".join(report.strengths),
            weaknesses="\n".join(report.weaknesses),
            features=features_str,
        )
