"""People aboard who matter: you, the captain, and the officers you sign on at the inns.

Everyone has the same nine skills (SKILLS), each from level 0 to 5, and a skill grows by doing it: a skill's
experience reaches the next level at the thresholds in data/economy.toml's [officers] levels. A person's level
is one more than the sum of their skills' levels.

Aboard, whoever knows a skill best does that work (sailing.Voyage.best) and learns from it; you learn a share
of what an officer does in your sight, and a cadet, a learner hired for nothing yet, learns from all the work
aboard. Officers ask more as they learn: an officer's fee and wage follow his level.

Each inn has a few officers seeking a berth (recruits()), named in the tongue of the port's realm
(data/people.toml), drawn afresh every few days.
"""
from dataclasses import dataclass, field
from random import Random

from gamedata import ECONOMY, load

RULES = ECONOMY["officers"]
LEVELS = RULES["levels"]  # experience to reach each level, from 0
TOP = len(LEVELS) - 1
EXPERIENCE = RULES["experience"]
EFFECTS = RULES["effects"]
SKILL_INFO = RULES["skills"]
SKILLS = tuple(SKILL_INFO)  # in the order the Crew page lists them
FIGHTING = ("arms", "marksmanship", "tactics")  # for fights at sea, still to come
JOBS = RULES["jobs"]
PEOPLE = load("people")
CAPTAIN = "the captain"


def level_for(experience):
    """The level a skill's experience has reached."""
    return max(level for level, needed in enumerate(LEVELS) if experience >= needed)


@dataclass
class Person:
    name: str
    job: str = CAPTAIN
    experience: dict[str, float] = field(default_factory=dict)  # by skill; a skill not listed has none

    @property
    def captain(self):
        return self.job == CAPTAIN

    @property
    def called(self):
        """How the game names them in a sentence."""
        return "you" if self.captain else f"{self.name}, your {self.job}"

    def level(self, skill):
        return level_for(self.experience.get(skill, 0.0))

    @property
    def skill_levels(self):
        return sum(self.level(skill) for skill in SKILLS)

    @property
    def overall(self):
        """Their level: one more than the sum of their skills' levels."""
        return 1 + self.skill_levels

    def progress(self, skill):
        """How far toward the skill's next level, from 0 to 1; 1 at the top."""
        level = self.level(skill)
        if level >= TOP:
            return 1.0
        low, high = LEVELS[level], LEVELS[level + 1]
        return (self.experience.get(skill, 0.0) - low) / (high - low)

    def learn(self, skill, amount):
        """Add experience to a skill. Returns the new level when it rose, else None."""
        if amount <= 0:
            return None
        before = self.level(skill)
        self.experience[skill] = min(LEVELS[-1], self.experience.get(skill, 0.0) + amount)
        after = self.level(skill)
        return after if after > before else None

    def set_level(self, skill, level):
        """Put a skill at the start of a level: for new recruits, old saves and tests."""
        self.experience[skill] = float(LEVELS[max(0, min(TOP, level))])

    def strongest(self):
        """Their skills from the best, as (skill, level), leaving out those they have no level in."""
        held = [(skill, self.level(skill)) for skill in SKILLS if self.level(skill)]
        return sorted(held, key=lambda entry: -entry[1])

    # --- terms
    @property
    def fee(self):
        """What he asks to sign on, now."""
        terms = JOBS.get(self.job, {})
        return terms.get("fee", RULES["fee_base"]) + RULES["fee_per_level"] * self.skill_levels

    @property
    def wage(self):
        """What he asks a day, now: as he learns, he asks more."""
        terms = JOBS.get(self.job, {})
        return terms.get("wage", RULES["wage_base"]) + RULES["wage_per_level"] * self.skill_levels

    # --- saving
    def saved(self):
        return {"name": self.name, "job": self.job, "experience": dict(self.experience)}

    @classmethod
    def restored(cls, data):
        return cls(data["name"], data.get("job", CAPTAIN),
                   {skill: float(value) for skill, value in data.get("experience", {}).items() if skill in SKILLS})


def tongue(realm):
    """The names a realm's officers bear."""
    return PEOPLE["tongues"][PEOPLE["realms"].get(realm, "english")]


def name_for(random, realm):
    names = tongue(realm)
    joined = names.get("joined")
    given, family = random.choice(names["given"]), random.choice(names["family"])
    return f"{given} {joined} {family}" if joined else f"{given} {family}"


def officer(random, job, realm, chief=None):
    """A new officer of a job, from a realm. His chief skills' level is drawn unless given; his lesser skills
    are always drawn, below his chief ones. He has made some way into each level."""
    terms = JOBS[job]
    person = Person(name_for(random, realm), job)
    top = chief if chief is not None else random.choice(RULES["chief"])
    for skill in terms["chief"]:
        person.set_level(skill, top)
    for skill in terms["lesser"]:
        person.set_level(skill, min(max(0, top - 1), random.choice(RULES["lesser"])))
    for skill, experience in list(person.experience.items()):
        level = level_for(experience)
        if 0 < level < TOP:
            person.experience[skill] += random.random() * 0.5 * (LEVELS[level + 1] - LEVELS[level])
    return person


def standard(job):
    """An officer of a job at its usual level (2 in his chief skills, 1 in his lesser ones): what the old
    officers without names became, and the one a test signs on by his job."""
    person = officer(Random(job), job, "england", chief=2)
    for skill in JOBS[job]["lesser"]:
        person.set_level(skill, 1)
    for skill in JOBS[job]["chief"]:
        person.set_level(skill, 2)
    return person


def recruits(seed, port, realm, period):
    """The officers seeking a berth at a port's inn in one period of RULES["recruit_days"] days. The same
    seed, port and period always give the same people, so they wait there until the period turns."""
    random = Random(f"{seed}:{port}:{period}")
    jobs = random.sample(list(JOBS), min(RULES["recruits"], len(JOBS)))  # no two of a job at one inn
    return [officer(random, job, realm) for job in jobs]
