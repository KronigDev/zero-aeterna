"""All sounds of the game and how they are described for the generator.

name: (how many, seconds, description or list of descriptions, what else matters)
What else: cut   "one" keeps only the first stroke, "all" keeps everything, "loop" is a seamless loop
           loud  loudness of the finished file compared with others, 1 is a sword on a shield
           flat  the same volume everywhere: interface, voices and messages
           far   how far it carries, 1 is normal
           most  how many of them may be heard at once
           pitch how much the pitch changes at random
"""
DRY = ", dry close clean recording, no music, no voices, no background noise"

SOUNDS = {
    # Weapons
    "sword_hit": (8, 0.9, ["Single iron sword blow glancing off a bronze-faced wooden shield, sharp metallic clang with short ring", "Two iron sword blades clash once, bright steel clang with short ringing tail", "Single sword cut biting into a wooden shield rim, metal and wood crack", "Quick sword slash whoosh followed by one hit on scale armour"], {"most": 5, "pitch": 0.07}),
    "axe_hit": (4, 0.9, ["Single heavy battle axe blow splitting a wooden shield, deep wooden crack with iron", "Heavy axe swing whoosh and one dull hit on leather armour and mail"], {"most": 4, "pitch": 0.07}),
    "mace_hit": (4, 0.9, ["Single heavy bronze mace blow on an iron helmet, dull metal bong and crunch", "Heavy mace swing and one blunt thud on scale armour"], {"most": 4, "pitch": 0.07}),
    "spear_hit": (7, 0.8, ["Single spear thrust, short whoosh then iron tip punching through a wooden shield", "Single spear tip scraping and clanking off a bronze shield, short", "Quick spear stab with a wooden shaft knock and a dull leather hit"], {"most": 5, "pitch": 0.08}),
    "pike_hit": (4, 0.9, ["Long heavy pike thrust, wooden shafts knocking together and one iron point hitting a shield", "Several long wooden pike shafts rattle against each other once and one hits a bronze shield"], {"most": 4, "pitch": 0.06}),
    "knife_hit": (4, 0.6, "Single quick knife stab, short cloth rustle and a dull soft hit", {"most": 3, "loud": 0.6, "pitch": 0.08}),
    "bow_shot": (6, 0.8, "Single wooden longbow shot: taut string twang and an arrow whooshing away quickly", {"most": 5, "loud": 0.6, "pitch": 0.08}),
    "crossbow_shot": (4, 0.8, "Single ancient crossbow trigger clack and strong string snap, bolt whizzes away", {"most": 4, "loud": 0.7, "pitch": 0.06}),
    "javelin_throw": (5, 0.7, "Single javelin throw: strong arm swing whoosh through the air with a flutter of cloth", {"most": 4, "loud": 0.5, "pitch": 0.08}),
    "sling_shot": (4, 1.0, "Leather sling makes one fast whirl through the air and releases a stone with a sharp snap", {"cut": "all", "most": 4, "loud": 0.55, "pitch": 0.08}),
    "volley": (3, 1.2, "A dozen archers on a wall release their bows at nearly the same moment, many string twangs and arrows whooshing away", {"cut": "all", "most": 3, "loud": 0.7, "pitch": 0.05}),
    "bolt_shot": (4, 1.2, "Ancient torsion bolt thrower fires once: heavy wooden slam, thick rope snap and a big bolt whooshing away", {"most": 4, "far": 1.4, "pitch": 0.05}),
    "catapult_shot": (4, 1.8, "Ancient stone throwing catapult fires once: ropes creak and release, massive wooden arm slams into the frame, frame rattles", {"cut": "all", "most": 3, "loud": 1.1, "far": 1.6, "pitch": 0.05}),
    "ram_hit": (5, 1.4, "Massive battering ram with bronze head crashes once into a thick wooden gate, deep boom, cracking wood and rattling chains", {"most": 3, "loud": 1.2, "far": 1.6, "pitch": 0.05}),
    "arrow_impact": (6, 0.5, ["Single arrow thuds into wood and quivers briefly", "Single arrow hits dirt with a short dull thud", "Single arrow hits leather armour with a short sharp thud"], {"most": 5, "loud": 0.5, "pitch": 0.1}),
    "javelin_impact": (4, 0.6, ["Single heavy javelin sticks into a wooden shield with a solid crack", "Single javelin lands in the ground with a dull thud and rattling shaft"], {"most": 4, "loud": 0.6, "pitch": 0.09}),
    "bolt_impact": (3, 0.8, "Single heavy iron bolt smashes through a wooden shield and splinters", {"most": 3, "loud": 0.85, "pitch": 0.07}),
    "sling_impact": (3, 0.5, "Single lead sling bullet hits a bronze shield with a sharp clack", {"most": 4, "loud": 0.5, "pitch": 0.1}),
    "stone_impact": (5, 1.8, "Large catapult stone smashes into a brick wall, heavy crash, stone chunks and dust falling", {"cut": "all", "most": 3, "loud": 1.1, "far": 1.7, "pitch": 0.06}),
    "building_collapse": (4, 4.0, ["Large ancient stone and timber building collapses, cracking beams, tumbling stones, dusty rumble fading out", "Mud brick house with tiled roof caves in, tiles shattering, beams breaking, dusty rumble fading out"], {"cut": "all", "most": 3, "loud": 1.2, "far": 2.0, "pitch": 0.06}),
    "ship_sinking": (2, 4.5, "Wooden warship breaks apart and sinks, hull cracking and groaning, rushing water and bubbles fading out", {"cut": "all", "most": 2, "loud": 1.0, "far": 1.8}),
    "fire": (2, 12.0, "Large wooden building burning steadily, crackling flames with low roar, seamless loop", {"cut": "loop", "most": 3, "loud": 0.55, "far": 1.3}),
    # Work
    "chop": (7, 0.7, "Single axe chop into a thick tree trunk, dry woody thud with small splinters", {"most": 4, "loud": 0.6, "pitch": 0.08}),
    "tree_falls": (3, 3.0, "Tall tree creaks, cracks and falls, crashing through branches and thudding on the forest floor", {"cut": "all", "most": 2, "loud": 0.8, "far": 1.3, "pitch": 0.08}),
    "mine_metal": (6, 0.7, "Single iron pickaxe strike on hard ore rock, bright metallic tink with tiny falling pebbles", {"most": 4, "loud": 0.55, "pitch": 0.08}),
    "mine_stone": (6, 0.7, "Single pickaxe strike on limestone, dull crunchy crack with crumbling stone", {"most": 4, "loud": 0.55, "pitch": 0.08}),
    "farm": (5, 0.9, ["Single sickle stroke cutting dry wheat stalks, crisp swish", "Single hoe stroke into loose garden soil with a little rustle of straw"], {"most": 3, "loud": 0.4, "pitch": 0.08}),
    "forage": (5, 0.9, "Hand rustling through a leafy berry bush and picking berries, short soft leaf rustle", {"cut": "all", "most": 3, "loud": 0.35, "pitch": 0.08}),
    "butcher": (4, 0.8, "Knife slicing through raw meat on a wooden block once, short wet cut", {"most": 2, "loud": 0.4, "pitch": 0.08}),
    "fishing": (3, 1.6, "Fishing net thrown into calm water, soft splash and dripping", {"cut": "all", "most": 2, "loud": 0.5, "pitch": 0.08}),
    "hammer": (7, 0.5, ["Single wooden mallet knock on a timber beam, solid construction sound", "Single iron hammer blow driving a nail into wood", "Single chisel strike on a stone block with small chips falling"], {"most": 4, "loud": 0.55, "pitch": 0.08}),
    "heal": (3, 1.6, "Soft shimmering bronze chimes with a warm breath of air, gentle healing blessing", {"cut": "all", "most": 2, "loud": 0.35, "pitch": 0.05}),
    "treasure": (2, 1.3, "Handful of ancient gold and silver coins poured into a leather pouch, bright jingle", {"cut": "all", "most": 2, "loud": 0.7}),
    "pack": (2, 2.2, "Wooden siege engine being folded and lashed down: ropes pulled tight, wooden pegs knocked in, planks creak", {"cut": "all", "most": 2, "loud": 0.7}),
    "unpack": (2, 2.2, "Wooden siege engine being set up: ropes loosened, heavy timber frame drops into place, wooden ratchet clicks", {"cut": "all", "most": 2, "loud": 0.7}),
    # Steps
    "step": (8, 0.4, ["Single leather sandal footstep on dry grass and earth, soft", "Single footstep on gravel path, soft leather sole"], {"most": 5, "loud": 0.22, "pitch": 0.12}),
    "march": (4, 1.2, "Two marching steps of a small group of armoured soldiers on earth, soft leather, light clink of armour", {"cut": "all", "most": 3, "loud": 0.35, "pitch": 0.06}),
    "hooves": (5, 0.8, "One horse walking on earth, two soft hoof steps, slight leather creak", {"cut": "all", "most": 4, "loud": 0.3, "pitch": 0.08}),
    "gallop": (4, 1.0, "One horse galloping past on earth, one quick triplet of hoof beats", {"cut": "all", "most": 4, "loud": 0.4, "pitch": 0.08}),
    "elephant_step": (4, 0.8, "Single very heavy elephant footstep, deep muffled ground thump", {"most": 3, "loud": 0.5, "pitch": 0.08}),
    "wheels": (3, 2.4, "Heavy wooden siege engine rolls slowly over earth, big wooden wheels creak and rumble", {"cut": "all", "most": 3, "loud": 0.5, "pitch": 0.06}),
    # Gates and ships
    "gate_open": (2, 2.2, "Heavy wooden city gate with iron hinges swings open, low creak and dull stop", {"cut": "all", "most": 2, "loud": 0.8, "far": 1.3}),
    "gate_close": (2, 2.2, "Heavy wooden city gate swings shut, creak, deep slam and iron bolt falling into place", {"cut": "all", "most": 2, "loud": 0.8, "far": 1.3}),
    "boat_order": (3, 1.6, "Oars of a small wooden boat dip into water once, soft splash and hull creak", {"cut": "all", "flat": True, "loud": 0.6}),
    "warship_order": (3, 2.0, "Ancient war galley sets off: deep drum beat, many oars dip into the water together, hull creaks", {"cut": "all", "flat": True, "loud": 0.7}),
    "ship_select": (2, 1.4, "Wooden ship hull creaks, ropes tighten and small waves lap against it", {"cut": "all", "flat": True, "loud": 0.6}),
    "siege_select": (3, 1.3, "Large wooden siege engine creaks, ropes under tension and one wooden knock", {"cut": "all", "flat": True, "loud": 0.6}),
    "siege_order": (3, 1.6, "Wooden siege engine starts to roll, wheels creak and rumble briefly", {"cut": "all", "flat": True, "loud": 0.6}),
    # Death
    "death_male": (10, 1.1, ["Adult man, short pained death groan in battle, breath leaves him", "Adult man, brief hurt cry cut short, ancient soldier struck down", "Adult man, low grunt and exhale as he collapses with armour clatter"], {"cut": "all", "dry": False, "most": 4, "loud": 0.6, "pitch": 0.08}),
    "death_female": (6, 1.0, ["Adult woman, short pained cry cut short, falls down", "Adult woman, brief gasp and moan as she collapses"], {"cut": "all", "dry": False, "most": 3, "loud": 0.6, "pitch": 0.06}),
    "death_horse": (3, 1.6, "Horse gives a short distressed whinny and falls heavily to the ground", {"cut": "all", "most": 3, "loud": 0.7, "pitch": 0.06}),
    "death_elephant": (2, 2.8, "Elephant gives a sad fading trumpet and collapses with a deep heavy thud", {"cut": "all", "most": 2, "loud": 0.95, "far": 1.5}),
    "death_camel": (2, 1.6, "Camel groans in distress and falls down", {"cut": "all", "most": 2, "loud": 0.7}),
    "death_animal": (3, 1.1, "Wild animal yelps briefly and falls into grass", {"cut": "all", "most": 3, "loud": 0.55, "pitch": 0.1}),
    # Animals
    "bear": (3, 1.8, "Brown bear growls deeply once", {"cut": "all", "most": 2, "loud": 0.75, "pitch": 0.06}),
    "lion": (3, 1.8, "Lion gives a deep short roar", {"cut": "all", "most": 2, "loud": 0.8, "far": 1.3, "pitch": 0.06}),
    "wolf": (3, 1.4, "Wolf snarls and growls threateningly", {"cut": "all", "most": 2, "loud": 0.65, "pitch": 0.06}),
    "crocodile": (2, 1.5, "Nile crocodile low hiss and bellowing growl", {"cut": "all", "most": 2, "loud": 0.65}),
    "hippo": (2, 1.7, "Hippopotamus deep wheezing honking grunts", {"cut": "all", "most": 2, "loud": 0.8}),
    "boar": (2, 1.2, "Wild boar aggressive grunt and snort", {"cut": "all", "most": 2, "loud": 0.65}),
    "bite": (4, 0.7, "Large predator lunges with a snarl and snaps its jaws once", {"cut": "all", "most": 3, "loud": 0.7, "pitch": 0.08}),
    "dog_attack": (4, 0.7, "Big war dog snarls and bites once", {"cut": "all", "most": 3, "loud": 0.65, "pitch": 0.08}),
    "dog": (4, 0.8, "Large mastiff dog barks twice", {"cut": "all", "most": 2, "loud": 0.6, "pitch": 0.06}),
    "horn_attack": (3, 0.9, "Bull snorts and rams with its horns, dull heavy hit", {"cut": "all", "most": 2, "loud": 0.7}),
    "elephant": (4, 1.8, "Asian elephant trumpets once, short", {"cut": "all", "most": 2, "loud": 0.8, "far": 1.4, "pitch": 0.05}),
    "elephant_rumble": (3, 1.6, "Elephant low friendly rumble and puff through the trunk", {"cut": "all", "most": 2, "loud": 0.65}),
    "elephant_attack": (4, 1.2, "Angry war elephant stomps and swings its tusks into shields, heavy crash with short trumpet", {"cut": "all", "most": 2, "loud": 0.95, "far": 1.4, "pitch": 0.06}),
    "camel": (3, 1.5, "Camel grumbles and groans softly", {"cut": "all", "most": 2, "loud": 0.6}),
    "cattle": (4, 1.7, "Cow moos once calmly", {"cut": "all", "most": 2, "loud": 0.55, "pitch": 0.08}),
    "chicken": (4, 1.0, "Hen clucks calmly a few times", {"cut": "all", "most": 2, "loud": 0.45, "pitch": 0.08}),
    "chicken_panic": (3, 1.0, "Frightened hen cackles loudly and flaps its wings", {"cut": "all", "most": 2, "loud": 0.55, "pitch": 0.08}),
    "goat": (4, 1.0, "Goat bleats once", {"cut": "all", "most": 2, "loud": 0.5, "pitch": 0.08}),
    "sheep": (4, 1.0, "Sheep baas once", {"cut": "all", "most": 2, "loud": 0.5, "pitch": 0.08}),
    "horse": (4, 1.4, ["Horse neighs once, friendly", "Horse snorts and blows softly through its nostrils"], {"cut": "all", "most": 2, "loud": 0.55, "pitch": 0.05}),
    "peacock": (3, 1.3, "Peacock calls once, loud wailing call", {"cut": "all", "most": 2, "loud": 0.5}),
    "pig": (4, 1.0, "Pig grunts and oinks", {"cut": "all", "most": 2, "loud": 0.5, "pitch": 0.08}),
    "pig_squeal": (3, 1.3, "Panicked pig squeals loudly", {"cut": "all", "most": 2, "loud": 0.6}),
    "whale": (2, 3.0, "Humpback whale surfaces, blows and slides back under water with a splash", {"cut": "all", "most": 1, "loud": 0.7, "far": 1.4}),
    # Interface
    "ui_click": (3, 0.5, "Very short soft wooden click, small carved wooden button pressed", {"flat": True, "loud": 0.35}),
    "ui_open": (1, 0.6, "Leather scroll quickly unrolled, short soft swish", {"cut": "all", "flat": True, "loud": 0.35}),
    "ui_close": (1, 0.6, "Leather scroll quickly rolled up and put down, short soft swish and tap", {"cut": "all", "flat": True, "loud": 0.35}),
    "ui_denied": (2, 0.6, "Two short dull knocks on hollow wood, low, saying no", {"cut": "all", "flat": True, "loud": 0.55}),
    "ui_chat": (1, 0.9, "Small bronze bell struck gently twice, friendly message notification", {"cut": "all", "flat": True, "loud": 0.45}),
    # The bell of a message with a second, higher stroke: somebody has written the name of the player.
    "ui_called": (1, 1.1, "Small bronze bell struck twice, the second stroke a fourth higher", {"cut": "all", "flat": True, "loud": 0.55}),
    "ui_pause": (1, 0.9, "Low frame drum hit with a soft fading bronze ring", {"cut": "all", "flat": True, "loud": 0.5}),
    "ui_flare": (1, 1.8, "Fire arrow is shot up into the sky, whoosh with sparkling shimmer", {"cut": "all", "flat": True, "loud": 0.6}),
    "alarm_attack": (3, 2.0, "Ancient war horn blows two short urgent low notes, warning of an attack", {"cut": "all", "flat": True, "loud": 0.8}),
    "alarm_animal": (2, 1.4, "Quick nervous frame drum roll, warning of a wild animal", {"cut": "all", "flat": True, "loud": 0.6}),
    "alarm_raise": (2, 2.8, "Large bronze town bell rings fast in alarm, several strokes", {"cut": "all", "loud": 0.9, "far": 2.5, "most": 2}),
    "alarm_end": (2, 2.4, "Large bronze town bell struck twice slowly and calmly, all is well", {"cut": "all", "loud": 0.8, "far": 2.5, "most": 2}),
    "researched": (2, 1.9, "Short proud flourish on kithara lyre with a small bronze cymbal, discovery made", {"cut": "all", "dry": False, "flat": True, "loud": 0.55}),
    "new_age": (2, 4.5, "Majestic ancient brass horns fanfare with deep drums and cymbal swell, a city rises to a new age", {"cut": "all", "dry": False, "flat": True, "loud": 0.85}),
    "ally_defeated": (1, 3.2, "Slow sorrowful low horn call with one muffled drum beat", {"cut": "all", "dry": False, "flat": True, "loud": 0.75}),
    "enemy_defeated": (1, 3.0, "Triumphant short ancient trumpet call with cheering drums", {"cut": "all", "dry": False, "flat": True, "loud": 0.8}),
    "trained_infantry": (2, 1.4, "Small troop of soldiers falls into line: two steps, shields and spears set down together", {"cut": "all", "flat": True, "loud": 0.5}),
    "trained_cavalry": (2, 1.5, "Horse snorts, bridle jingles and hooves stamp, rider ready", {"cut": "all", "flat": True, "loud": 0.5}),
    "trained_civilian": (2, 1.2, "Wooden door opens and light sandal steps walk out", {"cut": "all", "flat": True, "loud": 0.45}),
    "trained_priest": (2, 1.6, "Small temple bells and a soft incense burner chain swing once", {"cut": "all", "flat": True, "loud": 0.45}),
    "trained_ship": (2, 2.2, "New wooden ship slides from the slipway into the water with a splash", {"cut": "all", "flat": True, "loud": 0.6}),
    "trained_siege": (2, 1.6, "Heavy wooden siege engine rolls out of a workshop and stops with a creak", {"cut": "all", "flat": True, "loud": 0.55}),
    "placed": (3, 1.0, "Heavy stone block set down on the ground with a short dusty thud and wooden creak", {"cut": "all", "flat": True, "loud": 0.6}),
    "sel_tree": (2, 1.0, "Short breeze through leaves of a tree and a branch creak", {"cut": "all", "flat": True, "loud": 0.4}),
    "sel_fruit": (2, 0.8, "Short rustle of a berry bush and one plucked fruit", {"cut": "all", "flat": True, "loud": 0.4}),
    "sel_stone": (2, 0.8, "Two limestone rocks knock against each other once", {"cut": "all", "flat": True, "loud": 0.5}),
    "sel_metal": (2, 1.0, "Raw ore chunks clink with a metallic shimmer", {"cut": "all", "flat": True, "loud": 0.5}),
    "sel_treasure": (1, 1.0, "Old wooden chest lid creaks and coins glint with a short jingle", {"cut": "all", "flat": True, "loud": 0.5}),
    # Buildings: what one hears when one is chosen; the finished building adds a flourish.
    "sel_house": (2, 1.2, "Homely ancient house: wooden door latch, clay pot set down, faint hearth crackle", {"cut": "all", "flat": True, "loud": 0.5}),
    "sel_centre": (2, 1.6, "Busy ancient town square: murmuring crowd and one herald's horn note", {"cut": "all", "dry": False, "flat": True, "loud": 0.55}),
    "sel_barracks": (2, 1.4, "Ancient barracks yard: swords drawn from scabbards and spear butts hit the ground together", {"cut": "all", "flat": True, "loud": 0.5}),
    "sel_arsenal": (1, 1.4, "Ancient siege workshop: wooden ratchet turning, rope creak and a mallet knock", {"cut": "all", "flat": True, "loud": 0.5}),
    "sel_stable": (2, 1.4, "Horse stable: soft neigh, straw rustle and a hoof stamp", {"cut": "all", "flat": True, "loud": 0.5}),
    "sel_elephants": (1, 1.7, "Elephant stable: low elephant rumble, chain clinks", {"cut": "all", "flat": True, "loud": 0.55}),
    "sel_corral": (1, 1.5, "Animal pen: sheep and goat bleat, small neck bell", {"cut": "all", "flat": True, "loud": 0.45}),
    "sel_kennel": (1, 1.2, "Kennel: big dogs bark a few times behind a wooden fence", {"cut": "all", "flat": True, "loud": 0.5}),
    "sel_dock": (1, 1.7, "Harbour: gulls, small waves against a wooden pier and a rope creak", {"cut": "all", "flat": True, "loud": 0.5}),
    "sel_farmstead": (1, 1.4, "Farmyard: grain poured from a sack into a wooden bin, hen clucks", {"cut": "all", "flat": True, "loud": 0.45}),
    "sel_field": (2, 1.1, "Wind through a ripe wheat field, dry soft rustle", {"cut": "all", "flat": True, "loud": 0.4}),
    "sel_storehouse": (1, 1.3, "Storehouse: logs stacked and a heavy sack dropped", {"cut": "all", "flat": True, "loud": 0.5}),
    "sel_forge": (2, 1.4, "Blacksmith forge: two hammer blows on an anvil, fire hisses with bellows", {"cut": "all", "flat": True, "loud": 0.5}),
    "sel_market": (1, 1.7, "Ancient bazaar: lively haggling crowd murmur and coins on a scale", {"cut": "all", "dry": False, "flat": True, "loud": 0.5}),
    "sel_temple": (2, 2.0, "Ancient temple: low bronze gong and faint wordless choir in a stone hall", {"cut": "all", "dry": False, "flat": True, "loud": 0.5}),
    "sel_tower": (1, 1.2, "Watchtower: bowstring drawn tight, wooden floor creaks", {"cut": "all", "flat": True, "loud": 0.5}),
    "sel_wall": (1, 0.9, "Heavy stone block slides onto another one", {"cut": "all", "flat": True, "loud": 0.5}),
    "sel_palisade": (1, 0.8, "Wooden palisade post rammed into earth with one heavy knock", {"cut": "all", "flat": True, "loud": 0.5}),
    "sel_fortress": (2, 1.7, "Fortress: deep war drum beat, iron chains and guards shifting in armour", {"cut": "all", "flat": True, "loud": 0.6}),
    "sel_gate": (1, 1.1, "Iron bolt of a big gate slides and locks", {"cut": "all", "flat": True, "loud": 0.55}),
    "sel_wonder": (1, 2.8, "Monumental wonder: majestic low horns and shimmering cymbals swell in a huge stone space", {"cut": "all", "dry": False, "flat": True, "loud": 0.6}),
    "sel_theatre": (1, 1.9, "Ancient theatre: aulos double pipe phrase and applause from stone benches", {"cut": "all", "dry": False, "flat": True, "loud": 0.5}),
    "sel_library": (1, 1.3, "Ancient library: papyrus scrolls rustle and a scroll is set on a wooden shelf", {"cut": "all", "flat": True, "loud": 0.45}),
    "sel_gymnasium": (1, 1.5, "Ancient wrestling school: bare feet on sand, grunt and hand claps", {"cut": "all", "dry": False, "flat": True, "loud": 0.5}),
    "sel_mill": (1, 1.5, "Millstone grinds grain slowly with wooden gears", {"cut": "all", "flat": True, "loud": 0.5}),
    "sel_shrine": (1, 1.6, "Small stone shrine: wind chimes and a soft flute note", {"cut": "all", "dry": False, "flat": True, "loud": 0.45}),
    "sel_ruins": (1, 1.4, "Old ruins: wind through broken columns and a pebble falls", {"cut": "all", "flat": True, "loud": 0.45}),
    "done_small": (2, 1.8, "Builders finish: last mallet knock, short cheerful lyre pluck", {"cut": "all", "dry": False, "flat": True, "loud": 0.55}),
    "done_large": (2, 2.4, "Building completed: heavy stone set in place, short proud lyre and drum flourish", {"cut": "all", "dry": False, "flat": True, "loud": 0.6}),
    "done_war": (2, 2.2, "Military building completed: deep drum hit, shields struck together and short horn note", {"cut": "all", "dry": False, "flat": True, "loud": 0.6}),
    "done_holy": (1, 2.8, "Temple completed: bronze gong and short solemn choir chord", {"cut": "all", "dry": False, "flat": True, "loud": 0.6}),
    "done_wonder": (1, 5.0, "World wonder completed: huge drums, soaring ancient horns and choir, cheering crowd", {"cut": "all", "dry": False, "flat": True, "loud": 0.9}),
    # Surroundings
    "air_meadow": (1, 22.0, "Temperate European countryside on a summer day: varied songbirds near and far, light breeze in grass and leaves, seamless ambience", {"cut": "loop", "loud": 0.35}),
    "air_mediterranean": (1, 22.0, "Mediterranean countryside on a warm summer day: cicadas, distant songbirds, light wind in olive trees, seamless ambience", {"cut": "loop", "loud": 0.35}),
    "air_desert": (1, 22.0, "Open sandy desert: dry wind gusts, fine blowing sand, very rare distant bird, seamless ambience", {"cut": "loop", "loud": 0.35}),
    "air_savanna": (1, 22.0, "African savanna by day: insects buzzing, distant doves and hornbills, warm breeze in dry grass, seamless ambience", {"cut": "loop", "loud": 0.35}),
    "air_jungle": (1, 22.0, "Indian jungle by day: dense tropical birds, insects, light wind in big leaves, seamless ambience", {"cut": "loop", "loud": 0.35}),
    "air_winter": (1, 22.0, "Cold winter landscape: soft icy wind over snow, a distant raven once, seamless ambience", {"cut": "loop", "loud": 0.35}),
    "air_mountain": (1, 18.0, "High altitude wind, broad and soft, seamless ambience", {"cut": "loop", "loud": 0.35}),
    "air_shore": (1, 20.0, "Gentle small sea waves rolling onto a sandy beach, calm, soft foam, seamless ambience, no birds", {"cut": "loop", "loud": 0.4}),
    "air_town": (1, 22.0, "Ancient town from a distance: soft murmur of people, occasional hammer, goats and carts far away, seamless ambience", {"cut": "loop", "dry": False, "loud": 0.3}),
    "air_waterfall": (1, 14.0, "Medium waterfall rushing into a pool, steady, seamless ambience", {"cut": "loop", "loud": 0.5}),
    "air_rain": (1, 18.0, "Steady soft rain on grass and leaves, seamless ambience", {"cut": "loop", "loud": 0.4}),
}

# Sound groups of the original data and what is heard instead.
NAMES = {
    "attack/weapon/sword": "dog_attack", "attack/weapon/sword_attack": "sword_hit", "attack/weapon/spear_attack": "spear_hit", "attack/weapon/pike_attack": "pike_hit", "attack/weapon/knife_attack": "knife_hit",
    "attack/weapon/arrowfly": "volley", "attack/weapon/bow_attack": "bow_shot", "attack/weapon/bow_launch_building": "volley", "attack/weapon/javelin_attack": "javelin_throw", "attack/weapon/sling_attack": "sling_shot",
    "attack/siege/ballist_attack": "catapult_shot", "attack/siege/ballist_rome_attack": "catapult_shot", "attack/siege/ram_attack": "ram_hit", "attack/siege/ram_attack_order": "siege_order", "attack/siege/ram_move": "siege_order", "attack/siege/ram_trained": "trained_siege", "attack/siege/siege_select": "siege_select",
    "attack/impact/arrow_all": "arrow_impact", "attack/impact/arrow_impact": "arrow_impact", "attack/impact/arrow_metal": "bolt_impact", "attack/impact/javelin_impact": "javelin_impact", "attack/impact/siegeprojectilehit": "stone_impact",
    "attack/destruction/building_collapse_large": "building_collapse",
    "actor/fauna/animal/cattle_attack": "horn_attack", "actor/fauna/animal/elephant_attack": "elephant_attack", "actor/fauna/attack/lion": "bite",
    "actor/fauna/animal/cattle_death": "cattle", "actor/fauna/animal/chickens": "chicken_panic", "actor/fauna/animal/elephant_death": "death_elephant", "actor/fauna/animal/horse_death": "death_horse", "actor/fauna/animal/lion_death": "death_animal", "actor/fauna/animal/peacock_call": "peacock", "actor/fauna/animal/pig": "pig_squeal", "actor/fauna/animal/pig_death": "pig_squeal", "actor/fauna/animal/sheep": "sheep",
    "actor/fauna/death/death_animal_gen": "death_animal", "actor/fauna/death/death_camel": "death_camel", "actor/fauna/death/death_horse": "death_horse", "actor/fauna/death/goat": "goat",
    "actor/human/death/male_death": "death_male", "actor/human/death/female_death": "death_female", "actor/ship/warship_death": "ship_sinking",
    "actor/gate/stonegate_close": "gate_close", "actor/gate/stonegate_open": "gate_open", "interface/select/building/sel_gate": "sel_gate",
    "actor/ship/boat_move": "boat_order", "actor/ship/warship_move_01": "warship_order", "actor/ship/ship_select_01": "ship_select",
    "actor/human/movement/run": "step", "actor/human/movement/walk": "step", "actor/mounted/movement/walk": "hooves", "actor/singlesteps/steps_grass": "wheels", "actor/singlesteps/steps_grass_order": "siege_order", "actor/singlesteps/steps_gravel_trained": "trained_civilian",
    "resource/construction/con_wood": "hammer", "resource/foraging/forage_leaves": "forage", "resource/farming/farm": "farm", "resource/gathering/gather_meat": "butcher", "resource/mining/mining": "mine_metal", "resource/mining/pickaxe": "mine_stone", "resource/lumbering/lumbering": "chop",
    "interface/alarm/alarm_alert_0": "alarm_raise", "interface/alarm/alarm_alert_1": "alarm_end", "interface/alarm/alarm_attackplayer": "alarm_attack", "interface/alarm/alarm_attacked_gaia": "alarm_animal", "interface/alarm/alarm_defeated": "ally_defeated", "interface/alarm/alarm_defeated_ally": "ally_defeated", "interface/alarm/alarm_defeated_enemy": "enemy_defeated",
    "interface/alarm/alarm_invalid_building_placement": "ui_denied", "interface/alarm/alarm_no_idle_unit": "ui_denied",
    "interface/alarm/alarm_create_cav": "trained_cavalry", "interface/alarm/alarm_create_female": "trained_civilian", "interface/alarm/alarm_create_infantry": "trained_infantry", "interface/alarm/alarm_create_priest": "trained_priest", "interface/alarm/alarm_create_warship": "trained_ship", "interface/alarm/alarm_create_worker": "trained_civilian",
    "interface/alarm/alarm_phase": "new_age", "interface/alarm/alarm_upgradearmory": "researched",
    "interface/select/resource/sel_fruit": "sel_fruit", "interface/select/resource/sel_metal": "sel_metal", "interface/select/resource/sel_stone": "sel_stone", "interface/select/resource/sel_tree": "sel_tree",
}
for animal, usual in (("camel", "camel"), ("cattle", "cattle"), ("chickens", "chicken"), ("elephant", "elephant_rumble"), ("goat", "goat"), ("horse", "horse"), ("lion", "lion"), ("peacock", "peacock"), ("pig", "pig"), ("pig_flaming", "pig_squeal"), ("sheep", "sheep")):
    for moment in ("select", "order", "trained"):
        NAMES[f"actor/fauna/animal/{animal}_{moment}"] = usual
NAMES.update({"actor/fauna/animal/camel": "camel", "actor/fauna/movement/camel_order": "camel", "actor/fauna/animal/elephant_order": "elephant", "actor/fauna/animal/elephant_attack_order": "elephant", "actor/fauna/animal/elephant_trained": "elephant", "voice/global/civ_dog_bark": "dog", "voice/global/civ_dog_move": "dog"})
for place, chosen, done in (("barracks", "barracks", "war"), ("broch", "ruins", "large"), ("civ_center", "centre", "large"), ("corral", "corral", "small"), ("dock", "dock", "large"), ("elephant_stable", "elephants", "war"), ("farmstead", "farmstead", "small"), ("ffactri", "mill", "small"), ("field", "field", "small"), ("forge", "forge", "small"), ("fortress", "fortress", "war"), ("gate", "gate", "war"), ("greek_theater", "theatre", "large"), ("gymnasium", "gymnasium", "large"), ("house", "house", "small"), ("iber_monument", "shrine", "holy"), ("kennel", "kennel", "war"), ("library", "library", "large"), ("market", "market", "large"), ("range", "tower", "war"), ("stable", "stable", "war"), ("storehouse", "storehouse", "small"), ("temple", "temple", "holy"), ("temple_10", "temple", "holy"), ("theater", "theatre", "large"), ("tholos", "shrine", "large"), ("tower", "tower", "war"), ("universal", "house", "small"), ("wall", "wall", "small"), ("wonder", "wonder", "wonder")):
    NAMES[f"interface/select/building/sel_{place}"] = "sel_" + chosen
    NAMES[f"interface/complete/building/complete_{place}"] = "done_" + done

# Some kinds deserve more than the original gives them: (name of the kind contains, sound, what is heard instead).
KINDS = [
    ("axeman", "sword_hit", "axe_hit"), ("maceman", "sword_hit", "mace_hit"), ("crossbow", "bow_shot", "crossbow_shot"), ("bolt", "volley", "bolt_shot"), ("polybolos", "volley", "bolt_shot"), ("scorpio", "volley", "bolt_shot"), ("slinger", "arrow_impact", "sling_impact"),
    ("champion", "step", "march"), ("hero", "step", "march"), ("elephant", "wheels", "elephant_step"), ("arsenal", "sel_barracks", "sel_arsenal"), ("palisade", "sel_wall", "sel_palisade"), ("ruins", "sel_house", "sel_ruins"), ("treasure", "sel_house", "sel_treasure"),
    ("bear", "lion", "bear"), ("wolf", "lion", "wolf"), ("crocodile", "lion", "crocodile"), ("hippopotamus", "lion", "hippo"), ("boar", "lion", "boar"), ("whale", "lion", "whale"),
]

# Sounds of the display that belong to no object.
OWN = {"click": "ui_click", "open": "ui_open", "close": "ui_close", "denied": "ui_denied", "chat": "ui_chat", "called": "ui_called", "pause": "ui_pause", "flare": "ui_flare", "attacked": "alarm_attack", "attacked_gaia": "alarm_animal", "no_idle_unit": "ui_denied", "invalid_building_placement": "ui_denied", "placed": "placed", "researched": "researched", "new_age": "new_age", "treasure": "treasure", "tree_falls": "tree_falls", "heal": "heal", "packed": "pack", "unpacked": "unpack"}
