// Worst-case data for the Discover post cards (break-ui sweep 2026-12-22).
// Dev only, never shipped: paste into the browser console before the page
// loads, or pass as a Chrome DevTools initScript. It rewrites the feed
// response in the browser; nothing is written to the database.
// Covers: long Telugu title, Hindi title with GST, no place or pay,
// an unbroken web address, 0 and 400 days old, a 4-part locality.
(() => {
  const W = [
    { title: "మా ఇంటి వంటగదిలో కొత్త విద్యుత్ వైరింగ్ మరియు రెండు ఓవెన్‌లు, డీప్ ఫ్రీజర్ కోసం పాయింట్లు వేయడానికి అనుభవజ్ఞుడైన ఎలక్ట్రీషియన్ కావాలి", compensation_label: "Budget ₹12,50,000", compensation: "Budget ₹12,50,000", location_label: "Kukatpally Housing Board Colony, Phase 4", location: "Kukatpally Housing Board Colony, Phase 4", distance_km: 24.7, distance_label: "24.7 km away", posted_days_ago: 400 },
    { title: "हमारी दुकान के लिए अनुभवी अकाउंटेंट चाहिए जो GST रिटर्न, टैली और रोज़ का हिसाब संभाल सके", compensation_label: "₹18,000 – ₹35,000 a month", compensation: "₹18,000 – ₹35,000 a month", location_label: "Secunderabad Cantonment", location: "Secunderabad Cantonment", posted_days_ago: 0 },
    { title: "Cook", compensation_label: null, compensation: null, location_label: null, location: null, distance_km: null, distance_label: null, posted_days_ago: 1 },
    { title: "Website fix for www.khatri-family-sweets-and-namkeen-hyderabad.example.com", location_label: "Banjara Hills", location: "Banjara Hills" },
  ];
  let i = 0;
  const walk = (v) => {
    if (Array.isArray(v)) return v.forEach(walk);
    if (v && typeof v === "object") {
      if ("posted_days_ago" in v && "title" in v) Object.assign(v, W[i++ % W.length]);
      Object.values(v).forEach(walk);
    }
  };
  const real = window.fetch;
  window.fetch = async (...a) => {
    const r = await real(...a);
    const u = String(a[0]?.url ?? a[0]);
    if (!/opportunities\/feed\/(results|rows)/.test(u)) return r;
    const j = await r.clone().json();
    i = 0; walk(j);
    return new Response(JSON.stringify(j), { status: r.status, headers: r.headers });
  };
})();
