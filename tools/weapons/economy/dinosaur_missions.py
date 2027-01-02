"""Missions of the dinosaur mode. Same rows as hunter_missions.py. Conditions min_tier, max_tier and diet refer to the animal the player is."""

from hunter_missions import step

STORY = [
    ("dino_first_water", 1, 1, "drink", "", 1, "", {}, "First Water", "You wake up with the taste of dust in your mouth. Somewhere below, water is moving."),
    ("dino_hunger", 1, 1, "eat", "", 2, "", {}, "Hunger", "A body like yours wants feeding. Find something to eat, twice."),
    ("dino_this_is_mine", 1, 1, "mark", "", 2, "", {}, "This Is Mine", "The scent posts smell of strangers. Mark two of them."),
    ("dino_voice", 1, 1, "roar", "", 3, "", {}, "Voice", "Let the valley know. Roar in three different places."),
    ("dino_strength", 1, 2, "prey", "small", 1, "", {}, "Strength", "Something small thinks it can share your ground. Correct it."),
    ("dino_smoke", 1, 2, "repel_hunters", "", 2, "", {}, "Smoke on the Wind", "Two-legged ones with thunder in their hands. Drive two of them away."),
    ("dino_far_ridge", 1, 2, "reach", "viewpoint", 2, "", {}, "The Far Ridge", "From high ground you see everything that moves. Reach two lookouts."),
    ("dino_nest", 1, 3, "defend_nest", "", 1, "", {}, "The Nest", "They come for the eggs when you are away. So come back."),
    ("dino_old_bones", 1, 2, "reach", "bones", 1, "", {}, "Old Bones", "Your kind comes here to remember. You do not know why you know the way."),
    ("dino_challenge", 1, 4, "duel", "", 1, "", {}, "The Challenge", "An alpha has crossed your scent and did not turn back. Answer."),
    ("dino_drive_them_out", 1, 4, "repel_hunters", "", 6, "", {}, "Drive Them Out", "Their camps creep forward every night. Tonight they go back."),
    ("dino_ruler", 1, 5, "duel", "", 2, "", {}, "Ruler of the Valley", "Two alphas still sleep without fear. End that."),
]

CONTRACTS = [
    ("dino_long_drink", 1, 1, "drink", "", 3, "", {}, "Three Waters", "Drink at three times of thirst. Strong animals never wait until they have to."),
    ("dino_graze", 1, 1, "eat", "", 4, "", {"diet": "herbivore"}, "Green Season", "Eat four times while the leaves are young."),
    ("dino_gorge", 1, 1, "eat", "", 3, "", {"diet": "carnivore"}, "Full Belly", "Three good meals. What you take, nobody else gets."),
    ("dino_border", 1, 2, "mark", "", 4, "", {}, "Border Walk", "Walk the border of your land and mark four posts."),
    ("dino_forest_claim", 1, 2, "mark", "", 2, "dense_forest", {}, "Claim the Forest", "Two posts below the giant trees carry a rival's scent."),
    ("dino_echo", 1, 1, "roar", "", 4, "", {}, "Echo", "Roar from four places and listen to what answers."),
    ("dino_night_voice", 1, 2, "roar", "", 3, "", {"period": "night"}, "Night Voice", "After dark a roar carries twice as far. Use it three times."),
    ("dino_pests", 1, 2, "prey", "small", 3, "", {}, "Pests", "Three small ones have been stealing from your ground."),
    ("dino_raptor_war", 1, 3, "prey", "velociraptor", 3, "", {}, "Raptor War", "The pack tests everybody. Make it stop testing you."),
    ("dino_duckbill_hunt", 1, 3, "prey", "parasaurolophus", 1, "", {"diet": "carnivore"}, "Follow the Herd", "One duckbill at the edge of the herd is slower than the others."),
    ("dino_plates", 1, 3, "prey", "stegosaurus", 1, "", {"min_tier": 1}, "Mind the Tail", "A Stegosaurus stands on the best ground in the valley."),
    ("dino_clash_horns", 1, 4, "prey", "triceratops", 1, "", {"min_tier": 2}, "Clash of Horns", "Only one of you will use this path tomorrow."),
    ("dino_rival_hunter", 1, 4, "prey", "carnotaurus", 1, "", {"min_tier": 2}, "Rival", "The red runner hunts what you hunt. There is not enough for both."),
    ("dino_giants", 1, 5, "prey", "apex", 1, "", {"min_tier": 3}, "War of Giants", "The ground shakes when you meet. It should shake for somebody else."),
    ("dino_patrol", 1, 2, "repel_hunters", "", 3, "", {}, "Broken Patrol", "Three hunters follow your tracks. Let them find you."),
    ("dino_night_raid", 1, 3, "repel_hunters", "", 3, "", {"period": "night"}, "Night Raid", "Lanterns make them blind. Come out of the dark."),
    ("dino_guard", 1, 3, "defend_nest", "", 2, "", {}, "Guardian", "The nest needs you twice today."),
    ("dino_salt_and_stone", 1, 2, "reach", "cave", 2, "", {}, "Cool Stone", "Two caves, cool and dry. Learn where they are before the rain does."),
    ("dino_waterfall", 1, 2, "reach", "waterfall", 1, "", {}, "White Noise", "Behind the falling water nothing can hear you. Or you it."),
    ("dino_alpha_duel", 1, 4, "duel", "", 1, "", {}, "Scars", "An alpha stands on your hill."),
]

DAILY = [
    ("dino_daily_meal", 1, 1, "eat", "", 3, "", {}, "Daily Bread", "Eat three times."),
    ("dino_daily_water", 1, 1, "drink", "", 2, "", {}, "Watering Hole", "Drink twice."),
    ("dino_daily_mark", 1, 1, "mark", "", 3, "", {}, "Fresh Scent", "Mark three scent posts."),
    ("dino_daily_roar", 1, 1, "roar", "", 3, "", {}, "Good Morning", "Roar in three places."),
    ("dino_daily_prey", 1, 2, "prey", "", 2, "", {}, "Pecking Order", "Defeat two other dinosaurs."),
    ("dino_daily_hunters", 1, 2, "repel_hunters", "", 2, "", {}, "Unwanted Guests", "Drive two hunters away."),
    ("dino_daily_walk", 1, 1, "reach", "viewpoint", 1, "", {}, "High Ground", "Reach a lookout."),
    ("dino_daily_duel", 1, 4, "duel", "", 1, "", {}, "Worthy Opponent", "Defeat an alpha."),
]

EXPEDITIONS = [
    ("dino_great_walk", 1, 3, "The Great Walk", "The old ones walked this way every year. Your legs remember it.", [
        step("drink", "Drink before you leave"),
        step("reach", "Reach the grasslands", "grasslands"),
        step("eat", "Eat on the way", count=2),
        step("reach", "Reach the waterfall", "waterfall"),
        step("roar", "Let the valley hear you", count=2)]),
    ("dino_new_kingdom", 1, 4, "A New Kingdom", "The forest has no ruler this season.", [
        step("reach", "Enter the dense forest", "dense_forest"),
        step("mark", "Mark the scent posts of the forest", count=2, territory="dense_forest"),
        step("prey", "Defeat rivals", count=2),
        step("duel", "Defeat the alpha")]),
    ("dino_war_of_the_valley", 1, 5, "War of the Valley", "They have brought more hunters, more light and more noise than ever.", [
        step("repel_hunters", "Break the patrols", count=4),
        step("defend_nest", "Return to the nest and hold it"),
        step("mark", "Take the border back", count=3),
        step("repel_hunters", "Finish it", count=4)]),
]
