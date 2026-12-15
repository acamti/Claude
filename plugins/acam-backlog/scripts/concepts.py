"""The plugin's concepts and the rules on them, shared by every tracker (format of the mapping: shared/config.md)."""

# Every concept the skills use; each tracker's config section maps each one to its name in the tracker.
CONCEPTS = {
    "types": ["Epic", "User story", "Bug", "Task"],
    "statuses": ["In progress", "Developed", "In testing", "Tested", "Test failed", "On hold", "Closed", "Rejected"],
    "priorities": ["Low", "Normal", "High", "Immediate"],  # lowest first
}
LABEL = {"types": "Type", "statuses": "Status", "priorities": "Priority", "versions": "Version"}
# A Task may be added under a parent in any status except these.
TASK_PARENT_LOCKED = {"Closed", "Rejected"}
# The statuses that finish a work item.
DONE = {"Closed", "Rejected", "Tested"}
# The cards a board shows, as on OpenProject's story board, and the default board's columns with their statuses
# (trackers without boards of their own: files, gitea, github).
BOARD_TYPES = ["User story", "Bug"]
COLUMNS = [("Backlog", ["New", "Specified", "Scheduled"]),
           ("In progress", ["In progress", "Developed", "In testing", "Test failed"]),
           ("Ready to review", ["Tested"]), ("Blocked", ["On hold"]), ("Completed", ["Closed", "Rejected"])]


def free(status):
    """A status before the delivery (any status outside the concepts): Claude edits it without the user's
    confirmation, and its User stories and Bugs are ranked in the backlog."""
    return status not in CONCEPTS["statuses"]
