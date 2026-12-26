"""Made-up projects of different sizes, to look at in a browser. Run: python3 evals/explain/made_up.py <folder>"""
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "skills/explain/scripts"))
import story  # noqa: E402

FEATURES = [line.split(" | ") for line in """
Garden map | studio | a drawing of your garden. You drag beds, paths and trees to where they really are.
Plant list | library | all plants with a picture, the space they need and the months they like.
Calendar | tower | what to sow, plant and pick this week, and how far you are.
Watering plan | factory | which beds need water today. It does the sums itself every morning.
Swap seeds with friends | postoffice | a message to a friend who has the seeds you are looking for.
Weather for the coming week | lighthouse | sun, rain and wind for the place where you live.
My notes | camp | what you wrote down last year, next to the bed it belongs to.
Frost warning | lighthouse | a red bar on the evening before a cold night.
Shopping list | storehouse | what is missing in the shed, sorted by shop.
Money spent | bank | what the garden cost this year, month by month.
Learn to prune | school | short lessons with a question at the end of each.
Which plants like each other | courthouse | a warning when you put two plants together that don't get on.
Sign in | gate | your name and a password, so that only you change your garden.
Pictures through the year | storehouse | one picture of each bed per week, as a little film.
Bird sounds | stage | press a bird and listen to its song.
Compost | factory | what may go on the heap, and when it is ready.
Practice with seedlings | training | a small game: tell weeds from young vegetables.
Print the plan | launchpad | your garden on one sheet of paper, for in the shed.
Harvest diary | tower | how much you picked, and if it was more than last year.
Neighbors who help | postoffice | who waters the garden when you are away.
Settings | house | your place, your language and how large the letters are.
Greenhouse | house | the warmth inside, and when to open the window.
Questions from beginners | school | answers to what people ask most.
Rain barrel | storehouse | how full the barrel is, worked out from the rain of last week.
Works without internet | camp | the plan and your notes stay readable in the far corner of the garden.
Dark colors in the evening | lighthouse | a page that doesn't hurt your eyes after sunset.
Rules of the allotment | courthouse | how high a shed may be and when you may make noise.
Share your garden | launchpad | a link that shows your garden to others, without your notes.
Recipes | library | what to cook with what you picked today.
Plant doctor | school | press what the leaf looks like and read what is wrong.
Tools to borrow | gate | who has a ladder or a saw, and when you can fetch it.
Moon and sowing | tower | the days that old gardeners prefer for sowing.
Pots on a balcony | house | the same plan for people without a garden.
Bee counter | training | count bees for five minutes and compare with others.
Draw your own flower | studio | a picture for a plant that isn't in the list.
Sell what is left over | bank | a small stall with prices, for the people in your street.
Read aloud | stage | a voice that tells you the next step while your hands are dirty.
Old plans | library | the gardens of earlier years, side by side.
Paths and fences | studio | lines on the map, with their length.
Weekly letter | postoffice | an email on Sunday with the work of the coming week.
""".strip().splitlines()]
GROUPS = ["Plan the garden", "Day by day", "Look things up and learn", "Together with others", "Around the app",
          "Saved", "Things for the shed and the house", "Extras"]
REASONS = ["the place of every bed", "the plants to choose from", "what there is to do this week", "the beds that are dry", "the address of a friend",
           "rain and frost for the week", "what went wrong last year", "the evenings that are too cold", "what is missing", "the price of last year",
           "how to do it step by step", "the plants that don't get on", "who is asking", "the newest picture of each bed, or the last one that was not too dark"]
HUBS = [0, 1, 2, 5]  # in the shape "hub", almost everything needs these


def status(i):
    return {3: "cooking", 4: "planned"}.get(i % 7, "built")


def random_links(features, count, dice):
    pairs = [(a, b) for a in range(features) for b in range(features)
             if a != b and (status(b) != "planned" or status(a) == "planned")]
    return dice.sample(pairs, min(count, len(pairs)))


def hub_links(features=14, count=45):
    """Almost all features need the same four; two pairs need each other."""
    pairs = [(a, b) for b in HUBS for a in range(features) if a not in HUBS and (a + b) % 9]
    pairs += [(2, 5), (5, 2), (6, 8), (8, 6), (1, 0), (2, 0), (9, 8), (13, 6), (10, 8), (7, 3), (12, 9), (11, 7)]
    return pairs[:count]


def feature_text(i, links, group, dice, why):
    name, looks, sentence = FEATURES[i]
    file = f"garden/{'_'.join(name.lower().split()[:2])}.py"
    needs, used_by = [FEATURES[b][0] + (f" ({REASONS[b]})" if why and b < len(REASONS) else "") for a, b in links if a == i], [FEATURES[a][0] for a, b in links if b == i]
    linked = "; ".join([f"needs {', '.join(needs)}"] * bool(needs) + [f"used by {', '.join(used_by)}"] * bool(used_by))
    lines = [f"### {name}", f"**Status:** {status(i)}", f"**Looks like:** {looks}"] + [f"**Group:** {group}"] * bool(group)
    if status(i) == "planned":
        return "\n".join([*lines, f"**What is planned:** {sentence}", f"**Linked to:** {linked or 'nothing'}"])
    steps = [f"You open the page and it reads what you saved (`{file}`)", "It leaves out what doesn't fit the season",
             f"It draws the result, the newest first (`{file}`)", "You press something, and it is saved right away"]
    lines += [f"**What you see:** {sentence}", "**Where it lives:**", f"- `{file}`: does the work and draws it",
              "- `garden/saved/`: what you saved", "**What happens:**"]
    lines += [f"{k}. {step}" for k, step in enumerate(steps[:dice.randint(2, 4)], 1)]
    lines += ["**Choices made in the code:**",
              f"- It shows {dice.randint(5, 40)} things at most, without telling you. To change this: `{file}`"]
    lines += ["**Still to come:** a way to undo the last change"] * (status(i) == "cooking")
    return "\n".join([*lines, f"**Linked to:** {linked or 'nothing'}"])


def story_text(features, links, groups=None, tests=True, seed=1, why=False, walk=()):
    """A complete story. `links`: how many, or [(a, b)] with 'a needs b' as numbers of features.
    `groups`: how many, or their names; None writes no Group lines. `why`: the links say what they bring.
    `walk`: the features of one use, in order."""
    if features > len(FEATURES):
        raise ValueError(f"there are only {len(FEATURES)} made-up features")
    dice = random.Random(seed)
    links = random_links(features, links, dice) if isinstance(links, int) else links
    names = GROUPS[:groups] if isinstance(groups, int) else groups or [""]
    mine = [names[i] if i < len(names) else dice.choice(names) for i in range(features)]
    parts = ["# Garden planner, explained",
             "## In short\nPlan your garden on a map, and see every day what there is to do. It is a website for "
             "people with a garden, a balcony or a few pots.",
             *["## Follow one use\n" + "\n".join(f"{k}. {FEATURES[i][0]}: {FEATURES[i][2]}" for k, i in enumerate(walk, 1))] * bool(walk),
             "## Features", *[feature_text(i, links, mine[i], dice, why) for i in range(features)],
             "## Shared pieces\n- `garden/saved/`: everything you save, one file per garden.",
             "## Everything else\n" + "- **Tests:** we test cases such as an empty garden, a wrong password or a "
             "week without weather.\n" * tests + "- **Start:** `garden/start.py` opens the website.",
             "## Not sure\nWhat happens when two people change the same garden at once."]
    return story.sign("\n\n".join(parts) + "\n", "4be1a20", "2026-12-24")


RECIPES = """# recipe-box, explained

## In short
A small program that keeps your recipes in one place. You use it by typing numbers in a menu.

## Features

### Recipe collection
**Status:** built
**Looks like:** storehouse
**Group:** Keep and find your recipes
**What you see:** you add a recipe with its title and ingredients, and it is still there next time.
**Where it lives:**
- `recipes/add.py`: adds a recipe
- `recipes/store.py`: keeps the recipes in a file
**What happens:**
1. You type a title and the ingredients (`app.py`)
2. The recipe is checked and saved (`recipes/add.py`)
**Choices made in the code:**
- Recipes without a title are refused. To change this: `recipes/add.py`
**Linked to:** needs nothing; used by Search, Shopping list, Sharing

### Search
**Status:** built
**Looks like:** library
**Group:** Keep and find your recipes
**What you see:** you type a word and see the recipes that have it.
**Where it lives:**
- `recipes/search.py`: finds the recipes
**What happens:**
1. You type a word (`app.py`)
**Choices made in the code:**
- Capital letters don't matter. To change this: `recipes/search.py`
**Linked to:** needs Recipe collection

### Shopping list
**Status:** cooking
**Looks like:** market
**Group:** Shop and share
**What you see:** you name some recipes and get one list of what to buy.
**Where it lives:**
- `shopping/`: makes the list
**What happens:**
1. You type the titles (`app.py`)
2. The ingredients are put together (`shopping/list.py`)
**Choices made in the code:**
- The same thing twice is listed once. To change this: `shopping/list.py`
**Still to come:**
- Adding up the amounts
**Linked to:** needs Recipe collection

### Sharing
**Status:** planned
**Looks like:** postoffice
**Group:** Shop and share
**What is planned:** send a recipe to a friend by email.
**Linked to:** needs Recipe collection, Shopping list

### Colors
**Status:** built
**Looks like:** lighthouse
**Group:** Make it look nice
**What you see:** a dark or a light look.
**Where it lives:**
- `app.py`: the menu
**What happens:**
1. The menu is drawn (`app.py`)
**Choices made in the code:**
- None found.
**Linked to:** nothing

## Shared pieces
- `app.py`: the menu that starts everything.

## Everything else
- **Tests** (`tests/`): we test cases such as a recipe without a title.

## Not sure
Nothing.
"""


def long_words(text):
    """The same project, with words in the names that are wider than a house."""
    for short, long in {"Garden map": "Recommendations", "Plant list": "Benutzerverwaltung", "Calendar": "Internationalization",
                        "My notes": "Personalized recommendations", "Frost warning": "Straßenverkehrsordnung",
                        "Sign in": "Your name and a password so that only you and the people you trust can change what is in the garden"}.items():
        text = text.replace(short, long)
    return text


SHAPES = {
    "map": lambda: story.sign(RECIPES, "4be1a20", "2026-12-24"),  # the small project of make_fixture.sh
    "none": lambda: story_text(0, 0, tests=False),
    "one": lambda: story_text(1, 0, groups=1),
    "five": lambda: story_text(5, 5, groups=2, walk=[0, 1, 2]),
    "hub": lambda: story_text(14, hub_links(), groups=4, why=True, walk=[12, 0, 1, 7, 2, 0, 13]),
    "hub-old": lambda: story_text(14, hub_links()),
    "long": lambda: long_words(story_text(14, hub_links(), groups=4, why=True, walk=[12, 0, 1, 7, 2, 0, 13])),
    "thirty": lambda: story_text(30, 70, groups=6, why=True, walk=[12, 0, 1, 2, 13, 27, 20]),
}


def main(folder):
    import page
    folder = Path(folder).resolve()
    folder.mkdir(parents=True, exist_ok=True)
    for name, make in SHAPES.items():
        (folder / f"{name}.html").write_text(page.render(make(), folder), encoding="utf-8")
        print(folder / f"{name}.html")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
