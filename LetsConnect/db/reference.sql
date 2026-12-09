-- LetsConnect reference data: settings, the skills list, products and the legal
-- texts. No people. Safe to re-run; run by init.sh after the migrations.
-- The identity background jobs act as. It has no account, so nobody can sign in as it.
INSERT INTO letsconnect_identity.members (id, display_name, is_operator, operator_permissions, first_run_done)
VALUES ('sys_operator', 'LetsConnect', true, '{verification,content,commercial,analytics,moderation}', true) ON CONFLICT (id) DO NOTHING;

INSERT INTO letsconnect_integration.config (key, value) VALUES
('ranking_weights', '{"capability_fit":0.30,"intent_fit":0.10,"location_fit":0.20,"timing_fit":0.08,"value_fit":0.07,"eligibility_fit":0.10,"freshness":0.10,"trust":0.05,"max_consecutive_same":3}'),
('listing_ranking_weights', '{"text":0.35,"category":0.25,"distance":0.20,"verification":0.10,"freshness":0.10}'),
('notification_limits', '{"strong_match_threshold":0.62,"daily_cap":3,"digest_default_hour":19}'),
('freshness_days', '{"opportunity_reminder":14,"opportunity_stale":21,"opportunity_expire":45,"draft_reminder":5,"draft_archive":7,"verification_reconfirm_months":11,"verification_expiry_months":12}'),
('enquiry_limits', '{"per_day":20,"open_per_target":1,"no_response_days":7,"message_min":20,"message_max":1000}'),
('moderation_targets_hours', '{"low":72,"medium":48,"high":12,"critical":2}'),
('signal_allow_list', '["capability_fit","intent_fit","location_fit","timing_fit","value_fit","eligibility_fit","freshness","trust"]')
ON CONFLICT (key) DO NOTHING;

INSERT INTO letsconnect_listings.taxonomy_terms (kind, slug, name_en, name_hi, name_te, icon) VALUES
('category','accounting_tax',      'Accounting & Tax',           'लेखा और कर',           'అకౌంటింగ్ & పన్ను',       'calculate'),
('category','legal',               'Legal Services',             'कानूनी सेवाएँ',         'న్యాయ సేవలు',            'gavel'),
('category','home_repair',         'Home Repair & Trades',       'घर की मरम्मत',          'ఇంటి మరమ్మతులు',          'home_repair_service'),
('category','food_catering',       'Food & Catering',            'भोजन और केटरिंग',       'ఆహారం & క్యాటరింగ్',      'restaurant'),
('category','textiles_retail',     'Textiles & Retail',          'वस्त्र और खुदरा',        'వస్త్రాలు & రిటైల్',      'checkroom'),
('category','software_it',         'Software & IT',              'सॉफ्टवेयर और आईटी',     'సాఫ్ట్‌వేర్ & ఐటీ',       'code'),
('category','education',           'Education & Tutoring',       'शिक्षा और ट्यूशन',      'విద్య & ట్యూషన్',         'school'),
('category','design_architecture', 'Design & Architecture',      'डिज़ाइन और वास्तुकला',  'డిజైన్ & ఆర్కిటెక్చర్',   'architecture'),
('category','media_photo',         'Photography & Media',        'फोटोग्राफी और मीडिया',  'ఫోటోగ్రఫీ & మీడియా',      'photo_camera'),
('category','health_wellness',     'Health & Wellness',          'स्वास्थ्य',             'ఆరోగ్యం',                'spa'),
('category','automotive',          'Automotive',                 'ऑटोमोटिव',             'ఆటోమోటివ్',              'directions_car'),
('category','events',              'Events & Decor',             'कार्यक्रम और सजावट',    'ఈవెంట్స్ & డెకర్',        'celebration'),
('category','logistics',           'Logistics & Transport',      'लॉजिस्टिक्स',           'లాజిస్టిక్స్',            'local_shipping'),
('category','printing',            'Printing & Signage',         'प्रिंटिंग',             'ప్రింటింగ్',              'print'),
('category','handicraft',          'Handicraft & Artisans',      'हस्तशिल्प',             'హస్తకళలు',               'palette'),
('category','marketing',           'Marketing & Content',        'मार्केटिंग',            'మార్కెటింగ్',             'campaign'),
('capability','accounting',        'Accounting',                 'लेखांकन',              'అకౌంటింగ్', NULL),
('capability','gst_filing',        'GST filing',                 'जीएसटी फाइलिंग',        'GST ఫైలింగ్', NULL),
('capability','tax',               'Income tax',                 'आयकर',                 'ఆదాయపు పన్ను', NULL),
('capability','plumbing',          'Plumbing',                   'प्लंबिंग',              'ప్లంబింగ్', NULL),
('capability','electrical',        'Electrical work',            'बिजली का काम',          'ఎలక్ట్రికల్', NULL),
('capability','catering',          'Catering',                   'केटरिंग',               'క్యాటరింగ్', NULL),
('capability','events',            'Event management',           'इवेंट प्रबंधन',          'ఈవెంట్ నిర్వహణ', NULL),
('capability','textiles',          'Textiles',                   'वस्त्र',                'వస్త్రాలు', NULL),
('capability','wholesale',         'Wholesale supply',           'थोक आपूर्ति',            'హోల్‌సేల్', NULL),
('capability','software',          'Software development',       'सॉफ्टवेयर विकास',       'సాఫ్ట్‌వేర్ అభివృద్ధి', NULL),
('capability','react',             'React / frontend',           'रिएक्ट',                'రియాక్ట్', NULL),
('capability','python',            'Python / backend',           'पायथन',                 'పైథాన్', NULL),
('capability','tutoring',          'Tutoring',                    'ट्यूशन',                'ట్యూషన్', NULL),
('capability','mathematics',       'Mathematics',                 'गणित',                  'గణితం', NULL),
('capability','bakery',            'Baking',                      'बेकरी',                 'బేకరీ', NULL),
('capability','cakes',             'Custom cakes',                'कस्टम केक',             'కస్టమ్ కేకులు', NULL),
('capability','architecture',      'Architecture',                'वास्तुकला',              'ఆర్కిటెక్చర్', NULL),
('capability','interior_design',   'Interior design',             'इंटीरियर डिज़ाइन',      'ఇంటీరియర్ డిజైన్', NULL),
('capability','legal',             'Legal advice',                'कानूनी सलाह',           'న్యాయ సలహా', NULL),
('capability','property_law',     'Property law',                 'संपत्ति कानून',          'ఆస్తి చట్టం', NULL),
('capability','photography',       'Photography',                 'फोटोग्राफी',            'ఫోటోగ్రఫీ', NULL),
('capability','video_editing',     'Video editing',                'वीडियो संपादन',         'వీడియో ఎడిటింగ్', NULL),
('capability','car_repair',        'Car repair',                   'कार मरम्मत',            'కారు మరమ్మతు', NULL),
('capability','yoga',              'Yoga instruction',             'योग',                   'యోగా', NULL),
('capability','product_management','Product management',          'उत्पाद प्रबंधन',         'ప్రొడక్ట్ మేనేజ్‌మెంట్', NULL),
('capability','startup',           'Startup operations',           'स्टार्टअप',              'స్టార్టప్', NULL),
('capability','content_writing',   'Content writing',              'कंटेंट लेखन',            'కంటెంట్ రైటింగ్', NULL),
('capability','social_media',      'Social media',                 'सोशल मीडिया',           'సోషల్ మీడియా', NULL),
('capability','sales',             'Sales',                        'बिक्री',                 'అమ్మకాలు', NULL),
('capability','delivery',          'Delivery & logistics',         'डिलीवरी',               'డెలివరీ', NULL),
('capability','tailoring',         'Tailoring',                    'सिलाई',                 'కుట్టుపని', NULL),
('capability','printing',          'Printing',                     'प्रिंटिंग',              'ప్రింటింగ్', NULL),
('capability','handicraft',        'Handicraft',                   'हस्तशिल्प',              'హస్తకళ', NULL)
ON CONFLICT (kind, slug) DO NOTHING;
-- The migrations below are idempotent upserts that add parents, descriptions,
-- more trades and the other languages to the terms above.
\ir migrations/018-structured-opportunities.sql
\ir migrations/022-taxonomy-trade-roles.sql
\ir migrations/032-start-flow.sql

-- Prices are in the platform currency (US dollars), in cents. Tax is 0 until
-- the company's tax registration is known.
INSERT INTO letsconnect_commercial.products (id, version, kind, name, description, duration_days, billing, price_paise, tax_rate_bp, capabilities) VALUES
('boost_3d', 1,'boost','Boost: 3 days','Extra reach for 3 days',3,'one_time',500,0,'{}'),
('boost_7d', 1,'boost','Boost: 7 days','Extra reach for 7 days',7,'one_time',900,0,'{}'),
('boost_14d',1,'boost','Boost: 14 days','Extra reach for 14 days',14,'one_time',1500,0,'{}'),
('workspace_monthly',1,'workspace','Business Workspace, monthly','Team roles, campaigns, response tracking and analytics',30,'monthly',1900,0,'{multi_user,campaigns,response_tracking,analytics}'),
('workspace_annual', 1,'workspace','Business Workspace, annual','Team roles, campaigns, response tracking and analytics, two months free',365,'annual',19000,0,'{multi_user,campaigns,response_tracking,analytics}'),
('campaign_s',1,'campaign','Campaign: Starter','Up to 10 items, 14 days',14,'one_time',4900,0,'{}'),
('campaign_m',1,'campaign','Campaign: Season','Up to 10 items, 30 days',30,'one_time',8900,0,'{}')
ON CONFLICT (id, version) DO NOTHING;

-- DRAFT legal texts for development. A lawyer must replace them before launch.
INSERT INTO letsconnect_privacy.legal_documents (kind, version, language, title, body) VALUES
('terms', 1, 'en', 'Terms of use', 'Draft for development. LetsConnect helps people find work, hire and reach customers. You must be 18 or over. Post only real work and real services. Nobody may charge a person for applying to a job. Agreements are between the two people who make them.'),
('privacy', 1, 'en', 'Privacy notice', 'Draft for development. LetsConnect stores your name, email, country, skills, area and what you post, to run the service. Your email is never shown to other members. Your phone number is shown only to people you accept, or where you switch it on. You can download or delete your data from Profile, Privacy.')
ON CONFLICT (kind, version, language) DO NOTHING;
\ir migrations/031-marathi-kannada.sql
