/**
 * The privacy policy's version and who is behind ForKhatri.
 *
 * Changing POLICY_VERSION asks every member to read and agree again. Keep it equal to
 * identity-service app/components/agreement/interface.py (a test compares them).
 */
export const POLICY_VERSION = "2026-12-25";

/**
 * Filled in by the owner when ForKhatri is registered. While any line is empty ForKhatri is a preview:
 * the sign-in screen and the policy say so, and members who already joined are not asked to agree yet.
 * At launch fill in all four and raise POLICY_VERSION, so that everyone agrees to the final policy.
 */
export const OPERATOR = {
  legalName: "",
  address: "",
  email: "",
  grievanceOfficer: "",
};

export const IS_PREVIEW = Object.values(OPERATOR).some((value) => !value);
