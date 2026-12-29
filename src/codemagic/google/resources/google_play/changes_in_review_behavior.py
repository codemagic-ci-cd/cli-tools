from codemagic.models.enums import ResourceEnum


class ChangesInReviewBehavior(ResourceEnum):
    """
    https://developers.google.com/android-publisher/api-ref/rest/v3/edits/commit#changesinreviewbehavior
    """

    CHANGES_IN_REVIEW_BEHAVIOR_TYPE_UNSPECIFIED = "CHANGES_IN_REVIEW_BEHAVIOR_TYPE_UNSPECIFIED"
    CANCEL_IN_REVIEW_AND_SUBMIT = "CANCEL_IN_REVIEW_AND_SUBMIT"
    ERROR_IF_IN_REVIEW = "ERROR_IF_IN_REVIEW"
