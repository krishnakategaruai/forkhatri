// [IMP38 — Refactor C] Paid features (boosts, campaigns, entitlements,
// payments, performance) and operator (admin) tools.
import { seg, type Query, type VyaparClient } from "../client";

type Body = Record<string, unknown>;

/** [FR78] One credit is one post. */
export interface PostCredits {
  enabled: boolean;
  left: number;
  sources: { source: "free" | "plan" | "bought"; granted: number; left: number; resets_at: string | null }[];
  packs: { id: string; credits: number; price_paise: number; tax_paise: number; total_paise: number }[];
  plan_credits: number | null;
  /** [V-1] The plan the person holds, and the free promotion it includes. */
  plan?: { name: string; listing_id: string; renews_at: string | null; cancel_at_period_end: boolean } | null;
  included_boost?: { granted: number; left: number; resets_at: string | null } | null;
}

export function commercialApi(c: VyaparClient) {
  return {
    /** getPromotionOffer — only true when promoting this post could help */
    promotionOffer: (opportunityId: string) =>
      c.get<{ offer: boolean; replies: number; days_live: number; included: boolean }>("/v1/promotions/offer", { opportunity_id: opportunityId }),
    /** getPostCredits */
    postCredits: () => c.get<PostCredits>("/v1/post-credits"),
    /** buyPostCredits — the price and terms were shown and confirmed */
    buyPostCredits: (productId: string) =>
      c.post<{ id: string; checkout_url: string | null; notice: string | null }>("/v1/post-credits/orders", { product_id: productId, confirmed: true }),
    promotionOptions: <T = unknown>(targetKind: string, targetId: string) =>
      c.get<T>("/v1/promotions/options", { target_kind: targetKind, target_id: targetId }),
    createPromotion: <T = unknown>(body: Body) => c.post<T>("/v1/promotions", body),
    myPromotions: <T = unknown[]>() => c.get<T>("/v1/promotions/mine"),
    myPromotionsPage: <T = unknown>(page: { limit?: number; cursor?: string | null } = {}) =>
      c.get<{ items: T[]; next_cursor?: string | null }>("/v1/promotions/mine/page", { ...page }),
    getPromotion: <T = unknown>(id: string) => c.get<T>(`/v1/promotions/${seg(id)}`),
    cancelPromotion: <T = unknown>(id: string) => c.post<T>(`/v1/promotions/${seg(id)}/cancel`),
    confirmPromotionPurchase: <T = unknown>(id: string, body?: Body) => c.post<T>(`/v1/promotions/${seg(id)}/confirm-purchase`, body),
    campaignOptions: <T = unknown>(listingId: string) => c.get<T>("/v1/campaigns/options", { listing_id: listingId }),
    createCampaign: <T = unknown>(body: Body) => c.post<T>("/v1/campaigns", body),
    getCampaign: <T = unknown>(id: string) => c.get<T>(`/v1/campaigns/${seg(id)}`),
    confirmCampaignPurchase: <T = unknown>(id: string, body?: Body) => c.post<T>(`/v1/campaigns/${seg(id)}/confirm-purchase`, body),
    setCampaignItemsState: <T = unknown>(id: string, body: Body) => c.post<T>(`/v1/campaigns/${seg(id)}/items-state`, body),
    createEntitlement: <T = unknown>(body: Body) => c.post<T>("/v1/entitlements", body),
    confirmEntitlementPurchase: <T = unknown>(id: string, body?: Body) => c.post<T>(`/v1/entitlements/${seg(id)}/confirm-purchase`, body),
    setEntitlementRenewal: <T = unknown>(id: string, body: Body) => c.post<T>(`/v1/entitlements/${seg(id)}/renewal`, body),
    getOrder: <T = unknown>(orderId: string) => c.get<T>(`/v1/payments/orders/${seg(orderId)}`),
    simulateOrder: <T = unknown>(orderId: string, body?: Body) => c.post<T>(`/v1/payments/orders/${seg(orderId)}/simulate`, body),
    performance: <T = unknown>(targetKind: string, targetId: string, query?: Query) =>
      c.get<T>(`/v1/performance/${seg(targetKind)}/${seg(targetId)}`, query),
  };
}

export function adminApi(c: VyaparClient) {
  return {
    verificationQueue: <T = unknown[]>() => c.get<T>("/v1/admin/verification-queue"),
    decideVerification: <T = unknown>(id: string, action: string, body?: Body) => c.post<T>(`/v1/admin/verification-queue/${seg(id)}/${seg(action)}`, body),
    moderationQueue: <T = unknown[]>() => c.get<T>("/v1/admin/moderation-queue"),
    decideModerationCase: <T = unknown>(id: string, body: Body) => c.post<T>(`/v1/admin/moderation-cases/${seg(id)}/decide`, body),
    appeals: <T = unknown[]>() => c.get<T>("/v1/admin/appeals"),
    decideAppeal: <T = unknown>(id: string, body: Body) => c.post<T>(`/v1/admin/appeals/${seg(id)}/decide`, body),
    opportunitiesQueue: <T = unknown[]>() => c.get<T>("/v1/admin/opportunities-queue"),
    decideOpportunity: <T = unknown>(id: string, body: Body) => c.post<T>(`/v1/admin/opportunities-queue/${seg(id)}/decide`, body),
    staleQueue: <T = unknown[]>() => c.get<T>("/v1/admin/stale-queue"),
    staleBulk: <T = unknown>(body: Body) => c.post<T>("/v1/admin/stale-queue/bulk", body),
    taxonomy: <T = unknown>() => c.get<T>("/v1/admin/taxonomy"),
    marketplaceHealth: <T = unknown>() => c.get<T>("/v1/admin/marketplace-health"),
    audit: <T = unknown[]>(query?: Query) => c.get<T>("/v1/admin/audit", query),
    commercialOrders: <T = unknown[]>(kind?: string) => c.get<T>("/v1/admin/commercial/orders", { kind }),
    commercialProducts: <T = unknown[]>() => c.get<T>("/v1/admin/commercial/products"),
    createCommercialProduct: <T = unknown>(body: Body) => c.post<T>("/v1/admin/commercial/products", body),
    refund: <T = unknown>(body: Body) => c.post<T>("/v1/admin/commercial/refunds", body),
    commercialDiagnostics: <T = unknown>(kind: string, id: string) => c.get<T>(`/v1/admin/commercial/diagnostics/${seg(kind)}/${seg(id)}`),
  };
}
