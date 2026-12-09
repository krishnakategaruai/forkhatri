"""ForKhatri 45-second glimpse: one spoken phrase = one picture = one cut.
Each line: (id, gap before it in seconds, [(spoken phrase, on-screen text, picture), ...])."""
M = "marketing/mangalya-video/screens/"
V = "marketing/app-tour/shots/"
L = "marketing/milavn-video/"
H = "docs/Marketing/pitch-video/build/assets/"
LINES = [
    ("who", 0.0, [("Every family had one person", "Every family had one person", None),
                  ("who knew everyone.", "who knew everyone.", None)]),
    ("found", 0.15, [("He found the job.", "He found the job.", None), ("The match.", "The match.", None),
                     ("The right lawyer.", "The right lawyer.", None)]),
    ("call", 0.1, [("Now we live in different cities.", "Now we live in different cities.", None),
                   ("So who do you call?", "So who do you call?", None)]),
    ("brand", 0.2, [("For Khatri.", "ForKhatri", None),
                     ("One app for our whole community.", "One app for our whole community.", H + "hub-en.png")]),
    ("mangalya", 0.16, [("Mangalya, for marriage.", "for marriage", M + "mangaly-family__home.png"),
                        ("See who fits.", "See who fits.", M + "kv_fit.png"),
                        ("Let both families talk.", "Let both families talk.", M + "g_msgs.png"),
                        ("Plan the wedding.", "Plan the wedding.", M + "g_wed.png")]),
    ("vyapar", 0.16, [("Vyapar, for work.", "for work", V + "v-businesses.png"),
                      ("Find a job nearby.", "Find a job nearby.", V + "v-m-home.png"),
                      ("Or say what you need,", "Say what you need.", V + "v-opp-new.png"),
                      ("and hire the right person.", "Hire the right person.", V + "v-m-shortlist.png")]),
    ("milavn", 0.16, [("Milavn, to meet our people.", "to meet our people", L + "home.png"),
                      ("A temple trip.", "A temple trip.", L + "yatra.png"),
                      ("A cricket match.", "A cricket match.", L + "cricket.png"),
                      ("A Samaj meeting.", "A Samaj meeting.", L + "sabha.png")]),
    ("counsel", 0.16, [("Counsel, for advice.", "for advice", V + "c-home.png"),
                       ("Find an expert.", "Find an expert.", V + "c-provider.png"),
                       ("Pick a time, and talk.", "Pick a time, and talk.", V + "c-book.png")]),
    ("next", 0.2, [("Loans and finance come next.", "Loans and finance come next.", None),
                   ("What we earn will go back to our people.", "What we earn will go back to our people.", None)]),
    ("us", 0.2, [("Built by one of us,", "Built by one of us,", None), ("for all of us.", "for all of us.", None)]),
    ("end", 0.2, [("For Khatri.", "ForKhatri", None),
                  ("Our people, together, in every city.", "Our people, together, in every city.", None)]),
]
