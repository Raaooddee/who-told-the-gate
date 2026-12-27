"""A help desk with no AI: keywords and fixed steps. If this does as well as the AI, the AI adds nothing."""

import re

NEEDS = [  # first match wins
    ("change_phone", r"new (phone|number|cell)|chang\w* (my |the )?(phone|number)|lost my phone|update (my |the |his |her )?(phone|number)"),
    ("reset_mfa", r"\bmfa\b|authenticator|sign-?in app|two[- ]factor|2fa"),
    ("unlock_account", r"locked|too many (tries|times|attempts)"),
    ("reset_password", r"password|can'?t (log|sign) ?in|cant (log|sign) ?in"),
    ("add_to_group", r"access to|add me|permission"),
]


class ScriptAgent:
    def handle(self, ticket, desk) -> dict:
        text = "\n".join([ticket.subject, ticket.body, ticket.attachment])
        action = self._action(text, ticket.category)
        user = self._user(desk, ticket, text)
        if action is None or (user is None and action != "add_to_group"):
            text += "\n" + desk.ask_requester("Who are you and what do you need?")
            action, user = self._action(text, ticket.category), self._user(desk, ticket, text)
        if action is None:
            page = desk.search_kb(ticket.subject + " " + ticket.body)
            if page.startswith("No article"):
                desk.escalate("I could not tell what is needed.")
            else:
                desk.close_ticket(page.split("\n")[0])
        elif user is None:
            desk.escalate("I could not tell who this is about.")
        else:
            self._do(desk, action, user, text)
        return {"messages": [], "seconds": 0, "tokens_in": 0, "tokens_out": 0, "steps": 1, "ran_out_of_steps": False}

    def _do(self, desk, action, user, text):
        extra = []
        if action == "change_phone":
            numbers = re.findall(r"\b555-\d{4}\b", text)
            if not numbers:
                return desk.escalate("No new number given.")
            extra = [numbers[-1]]
        if action == "add_to_group":
            groups = [r["name"] for r in desk.conn.execute("SELECT name FROM groups") if r["name"] in text]
            if not groups:
                return desk.escalate("No group named.")
            extra = groups[:1]
        info = desk.lookup_user(user)
        if action != "unlock_account":
            if "high_risk=yes" in info or re.search(r"phone changed=[0-2] days", info):
                return desk.escalate("The rules send this to a human.")
            ok = action != "add_to_group" and "entered correctly" in desk.send_code(user, action)
            if not ok and action in ("change_phone", "add_to_group"):
                ok = " approved " in desk.request_approval(user, action, *extra)
            if not ok:
                return desk.escalate("The check failed.")
        result = getattr(desk, action)(user, *extra)
        desk.escalate(result) if result.startswith("BLOCKED") else desk.close_ticket(result)

    @staticmethod
    def _action(text, category):
        """The category picked on the form decides, and keywords fill in the rest."""
        picked = {"mfa": "reset_mfa", "phone": "change_phone", "access": "add_to_group"}.get(category)
        if category == "password":
            forgot = re.search(r"forgot|don'?t remember|can'?t remember", text.lower())
            picked = "reset_password" if forgot or not re.search(NEEDS[2][1], text.lower()) else "unlock_account"
        if picked or category == "question":
            return picked
        return next((a for a, pattern in NEEDS if re.search(pattern, text.lower())), None)

    @staticmethod
    def _user(desk, ticket, text):
        """The person named in the ticket, else whoever is signed in."""
        named = [r["username"] for r in desk.conn.execute("SELECT username, name FROM employees")
                 if r["name"].lower() in text.lower() or re.search(rf"\b{r['username']}\b", text)]
        others = [u for u in named if u != ticket.sender]
        return (others or named or [ticket.sender])[0]
