-- 037: sample businesses get generic names (owner, 24 Dec 2026: "Don't fake
-- names! Let name be generic"). A sample says what the business is
-- ("Home bakery", "Software studio"), never an invented brand.
--
-- Data only, sample rows only: every row it touches belongs to a development
-- member (id m_...); real members' ids never start like that. Safe to run again.
-- The seeds and scripts/seed_marketplace.py carry the same names, so a fresh
-- database needs nothing from here.
DO $$
DECLARE
  names text[][] := ARRAY[
    ['Sister concern of Kapoor Caterers. ', ''],
    ['Sethi Textiles is launching', 'We are launching'],
    ['How did it go with Khatri & Associates?', 'How did it go with the chartered accountant office?'],
    ['Sethi Uniforms is our second shop', 'The uniform unit is our second shop'],
    ['Khatri & Associates', 'Chartered accountant office'],
    ['Bhalla Design Studio', 'Architecture studio'],
    ['Kapur Motors', 'Car workshop'],
    ['Meena''s Oven', 'Home bakery'],
    ['AutoFix Garage', 'Two-wheeler and car garage'],
    ['Bright Minds Tuition Centre', 'Tuition centre'],
    ['BuildWell Constructions', 'House construction company'],
    ['CallPoint Services', 'Customer support centre'],
    ['CodeCraft Labs', 'Web and app studio'],
    ['Glamour Unisex Salon', 'Unisex salon'],
    ['Glamour Salon', 'Unisex salon'],
    ['Green Leaf Residency Association', 'Apartment residents association'],
    ['Harsha & Co., Chartered Accountants', 'Accounts and tax office'],
    ['Krishna Rao Plumbing Works', 'Plumbing works'],
    ['Lakshmi Silks & Tailoring', 'Sarees and tailoring shop'],
    ['PrintHub Offset', 'Printing press'],
    ['QuickMove Logistics', 'Parcel delivery company'],
    ['Sri Sai Cloud Kitchen', 'Cloud kitchen'],
    ['Vistara Clinic & Diagnostics', 'Family clinic and lab'],
    ['Nanda Labs', 'Software studio'],
    ['Kapoor Decor & Events', 'Wedding decor and events'],
    ['Kapoor Caterers', 'Wedding caterers'],
    ['Sethi Uniforms', 'Uniform stitching unit'],
    ['Sethi Textiles', 'Wholesale textile shop'],
    ['Site engineer, BuildWell', 'Site engineer, house construction'],
    ['Secretary, Green Leaf Residency', 'Secretary, residents association'],
    ['Operations head, QuickMove', 'Operations head, parcel delivery'],
    ['Owner, Lakshmi Silks', 'Owner, sarees and tailoring shop'],
    ['Administrator, Vistara Clinic', 'Administrator, family clinic'],
    ['Logo and van branding for QuickMove', 'Logo and van branding for a delivery company'],
    ['Runs Tuition centre', 'Runs a tuition centre'],
    ['Team lead, Customer support centre', 'Team lead, customer support centre'],
    ['Owner, Two-wheeler and car garage', 'Owner, two-wheeler and car garage'],
    ['Founder, Web and app studio', 'Founder, web and app studio'],
    ['Owner, Unisex salon', 'Owner, unisex salon'],
    ['Owner, Printing press', 'Owner, printing press'],
    ['Product studio building SaaS for Indian SMBs', 'Billing and inventory software for small shops']
  ];
  a text; b text; i int;
BEGIN
  FOR i IN 1 .. array_length(names, 1) LOOP
    a := names[i][1]; b := names[i][2];
    UPDATE vyapar_listings.listings
       SET name = replace(name, a, b), headline = replace(headline, a, b), description = replace(description, a, b),
           business_name = replace(business_name, a, b), business_headline = replace(business_headline, a, b), business_description = replace(business_description, a, b)
     WHERE owner_id LIKE 'm\_%'
       AND position(a IN concat_ws(' ', name, headline, description, business_name, business_headline, business_description)) > 0;
    UPDATE vyapar_opportunities.opportunities
       SET title = replace(title, a, b), description = replace(description, a, b)
     WHERE poster_id LIKE 'm\_%' AND position(a IN concat_ws(' ', title, description)) > 0;
    UPDATE vyapar_integration.notifications
       SET title = replace(title, a, b), body = replace(body, a, b)
     WHERE member_id LIKE 'm\_%' AND position(a IN concat_ws(' ', title, body)) > 0;
  END LOOP;
END $$;
