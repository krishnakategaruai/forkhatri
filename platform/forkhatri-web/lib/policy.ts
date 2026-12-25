/**
 * The privacy policy's version and who is behind ForKhatri.
 *
 * Changing POLICY_VERSION asks every member to read and agree again. Keep it equal to
 * identity-service app/components/agreement/interface.py (a test compares them).
 */
export const POLICY_VERSION = "2026-12-25";

/** Filled in by the owner. While any line is empty the policy page says it is a draft. */
export const OPERATOR = {
  legalName: "",
  address: "",
  email: "",
  grievanceOfficer: "",
};

export const POLICY_IS_DRAFT = Object.values(OPERATOR).some((value) => !value);
