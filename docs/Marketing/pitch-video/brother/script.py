"""ForKhatri, the brother (45 seconds). One story: what the brother did, that he is gone, and ForKhatri doing the same four things.
Each line: (id, gap before it in seconds, [(spoken phrase, on-screen text, picture), ...]).
A picture is a drawn scene ("art:house") or a real app screen."""
M = "marketing/mangalya-video/screens/"
V = "marketing/app-tour/shots/"
L = "marketing/milavn-video/"
LINES = [
    ("house", 0.0, [("Every house used to have a brother.", "Every house used to have a brother.", "art:house")]),
    ("match", 0.28, [("He found the right match for marriage.", "He found the right match for marriage.", "art:match")]),
    ("earn", 0.25, [("He helped you earn.", "He helped you earn.", "art:earn")]),
    ("advice", 0.25, [("He gave you good advice.", "He gave you good advice.", "art:advice")]),
    ("friends", 0.25, [("He knew everyone, and brought people together.", "He knew everyone, and brought people together.", "art:friends")]),
    ("gone", 0.55, [("Today, we don't have him.", "Today, we don't have him.", "art:gone")]),
    ("why", 0.6, [("That's why we have For Khatri.", "That’s why we have", "brand")]),
    ("mangalya", 0.45, [("For marriage, Mangalya.", "For marriage", M + "mangaly-family__home.png"),
                        ("See why a match fits,", "See why a match fits.", M + "kv_fit.png"),
                        ("and let both families talk.", "Let both families talk.", M + "g_msgs.png")]),
    ("vyapar", 0.35, [("For earning, Vyapar.", "For earning", V + "v-m-home.png"),
                      ("Find work near your home,", "Find work near your home.", V + "v-m-home.png"),
                      ("or hire the right person.", "Hire the right person.", V + "v-m-shortlist.png")]),
    ("counsel", 0.35, [("For advice, Counsel.", "For advice", V + "c-provider.png"),
                       ("Choose an expert whose experience is checked,", "Experts whose experience is checked.", V + "c-provider.png"),
                       ("and talk on video.", "Book a time. Talk on video.", V + "c-book.png")]),
    ("milavn", 0.35, [("For friends, Milavn.", "For friends", L + "yatra.png"),
                      ("Join trips and Samaj meetings,", "Join trips and Samaj meetings.", L + "yatra.png"),
                      ("and never feel alone in a new city.", "Never feel alone in a new city.", L + "chat.png")]),
    ("end", 0.5, [("For Khatri.", "ForKhatri", "art:home"),
                  ("A brother for every house.", "A brother for every house.", "art:home")]),
]
