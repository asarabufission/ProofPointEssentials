class ProofpointAutomationError(Exception):
    pass


class LoginError(ProofpointAutomationError):
    pass


class NavigationError(ProofpointAutomationError):
    pass


class ScrapeError(ProofpointAutomationError):
    pass


class DatabaseError(ProofpointAutomationError):
    pass