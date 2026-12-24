// [FE2 — imp-backend-a §4] The two-level taxonomy (category → specialty),
// each with a one-line plain-language description, localized by the server.
// Shared: FE1's hiring screens (useTaxonomyTree) and FE2's desktop
// Hire / Find work menu and outcome pages read the same domain.
import type { VyaparClient } from "../client";

export interface TaxonomySpecialty {
  slug: string;
  label: string;
  description?: string | null;
}

export interface TaxonomyCategory {
  slug: string;
  label: string;
  description?: string | null;
  icon?: string | null;
  children?: TaxonomySpecialty[];
}

export interface TaxonomyTree {
  language?: string;
  categories: TaxonomyCategory[];
}

// The list of trades changes a few times a year and four parts of one page ask
// for it: they share one request per language for ten minutes.
const trees = new Map<string, { at: number; tree: Promise<TaxonomyTree> }>();

export function taxonomyApi(c: VyaparClient) {
  return {
    /** getTaxonomyTree */
    tree: () => {
      const load = () => c.get<TaxonomyTree>("/v1/taxonomy/tree");
      if (typeof window === "undefined") return load();
      const key = `${c.baseUrl} ${c.language}`;
      const hit = trees.get(key);
      if (hit && Date.now() - hit.at < 600_000) return hit.tree;
      const tree = load();
      trees.set(key, { at: Date.now(), tree });
      tree.catch(() => trees.delete(key));
      return tree;
    },
  };
}

export type TaxonomyApi = ReturnType<typeof taxonomyApi>;
