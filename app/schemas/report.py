from .common import BaseAgentOutput


class ReportOutput(BaseAgentOutput):
    report_path: str
    report_format: str
