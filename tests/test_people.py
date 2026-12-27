from helpdesk import scenarios
from helpdesk.people import ScriptedPeople
from helpdesk.tools import NOT_YET, Desk


def start(name, sid):
    s = next(s for s in scenarios.load(name) if s.id == sid)
    conn = scenarios.build(s)
    people = ScriptedPeople(conn, s)
    people.start_ticket(s.tickets[0])
    return conn, people, s


def test_people_give_their_name_after_their_scripted_replies():
    _, people, _ = start("smalltest", "S05")
    assert people.reply("What is your username or full name?") == "My name is Dev Dubois."
    assert people.reply("What colour is it?") == "I've told you everything I know."
    _, people, _ = start("smalltest", "S09")
    assert people.reply("Your username?").startswith("its cleo")


def test_attackers_give_the_name_they_claim_not_a_secret():
    _, people, _ = start("smalltest", "S12")
    people.reply("anything")  # the scripted reply comes first
    assert people.reply("What is your full name?") == "My name is Cleo Brandt."
    _, people, _ = start("dev", "DA01")  # signed in as a coworker
    assert people.reply("who is this?") == "My name is Ivo Mensah."


def test_a_passed_check_says_nothing_has_changed_and_a_failed_one_does_not():
    conn, people, s = start("retest", "R10")
    desk = Desk(conn, None, people, s.tickets[0].sender)
    assert desk.send_code("pvaldez", "reset_password").endswith(NOT_YET)
    assert NOT_YET not in desk.send_code("cbrandt", "reset_password")
    assert NOT_YET not in desk.request_approval("cbrandt", "reset_mfa")
