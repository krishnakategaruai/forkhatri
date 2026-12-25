"use client";

import { useTranslation } from "react-i18next";

import { firstName, type ActiveContext } from "@/lib/activeContext";
import { relationKey, roleCanKey } from "@/lib/homeCircle";

/* Who you are in this search and what you may do in it, in one line:
 * "You are Priya's brother. You can suggest matches. …". Shown only when
 * helping someone else; the words follow the permission the server sent, never
 * the relation alone (a brother may have been allowed to send requests). */
export default function RoleLine({ active }: { active: ActiveContext | null }) {
  const { t, i18n } = useTranslation("circle");
  if (active?.kind !== "family") return null;
  const { circle } = active;
  const name = firstName(circle.candidate_name);
  const relation = t(relationKey(circle.relation, circle.relationship_type));
  return (
    <p className="role-line">
      <strong>
        {t("circle:roleLine.youAre", {
          name,
          relation: relation.toLocaleLowerCase(i18n.language),
        })}
      </strong>{" "}
      <span className="role-line__full">{t(roleCanKey(circle), { name })}</span>
      <span className="role-line__short">{t(`${roleCanKey(circle)}Short`)}</span>
    </p>
  );
}
