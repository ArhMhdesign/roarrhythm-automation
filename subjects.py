"""
What a clip must show for each topic, by topic index.
"snow leopard | irbis" means (snow AND leopard) OR irbis. Singular words.
Every topic needs an entry; tests fail if one is missing.
"""
MUST = {
    0: 'butterfly',  # Butterflies
    1: 'eagle',  # Eagles
    2: 'coral | reef | tropical fish',  # Ocean Coral Reefs
    3: 'wolf',  # Wolves
    4: 'bee | honeybee | bumblebee',  # Bees
    5: 'dolphin',  # Dolphins
    6: 'elephant',  # Elephants
    7: 'aurora | northern light | polar light',  # Northern Lights
    8: 'hummingbird | colibri',  # Hummingbirds
    9: 'deep sea | deep ocean | jellyfish | underwater ocean | underwater sea | underwater',  # Oceans Deep
    10: 'lion',  # Lions
    11: 'forest',  # Forests
    12: 'octopus',  # Octopuses
    13: 'dragonfly',  # Dragonflies
    14: 'tiger',  # Tigers
    15: 'gorilla',  # Gorillas
    16: 'penguin',  # Penguins
    17: 'polar bear',  # Polar Bears
    18: 'cheetah',  # Cheetahs
    19: 'flamingo',  # Flamingos
    20: 'blue whale | whale',  # Blue Whales
    21: 'sea turtle | turtle underwater | turtle ocean | turtle sea | turtle reef',  # Sea Turtles
    22: 'snow leopard | irbis',  # Snow Leopards
    23: 'owl',  # Owls
    24: 'fox',  # Red Foxes
    25: 'white shark | shark',  # Great White Sharks
    26: 'peacock | peafowl',  # Peacocks
    27: 'zebra',  # Zebras
    28: 'firefly | lightning bug | glow worm',  # Fireflies
    29: 'giraffe',  # Giraffes
    30: 'kangaroo | wallaby',  # Kangaroos
    31: 'meerkat | suricate',  # Meerkats
    32: 'crocodile | alligator | caiman',  # Crocodiles
    33: 'horse | mustang',  # Wild Horses
    34: 'jellyfish | medusa',  # Jellyfish
    35: 'puffin',  # Puffins
    36: 'lemur',  # Lemurs
    37: 'otter',  # Sea Otters
    38: 'koala',  # Koalas
    39: 'capybara',  # Capybaras
    40: 'manta | manta ray | stingray',  # Manta Rays
    41: 'orangutan | orang utan',  # Orangutans
    42: 'macaque | snow monkey | japanese monkey',  # Snow Monkeys
    43: 'macaw | ara parrot',  # Macaws
    44: 'chameleon',  # Chameleons
    45: 'sea lion | seal',  # Sea Lions
    46: 'narwhal',  # Narwhals
    47: 'pangolin',  # Pangolins
    48: 'sun bear | malayan bear',  # Sun Bears
    49: 'komodo | monitor lizard',  # Komodo Dragons
    50: 'whale shark',  # Whale Sharks
    51: 'humpback | whale',  # Humpback Whales
    52: 'orca | killer whale',  # Orcas
    53: 'axolotl',  # Axolotls
    54: 'wild dog | painted dog | lycaon',  # African Wild Dogs
    55: 'seahorse | sea horse',  # Seahorses
    56: 'moose | elk',  # Moose
    57: 'jaguar',  # Jaguars
    58: 'hippo | hippopotamus',  # Hippos
    59: 'rhino | rhinoceros',  # Rhinos
    60: 'manatee | dugong | sea cow',  # Manatees
    61: 'monarch | butterfly orange',  # Monarch Butterflies
    62: 'wolverine',  # Wolverines
    63: 'mantis shrimp',  # Mantis Shrimp
    64: 'clownfish | anemonefish | clown fish | nemo',  # Clownfish
    65: 'lynx',  # Lynx
    66: 'toucan',  # Toucans
    67: 'golden eagle | eagle',  # Golden Eagles
    68: 'dolphin',  # Spinner Dolphins
    69: 'albatross',  # Albatrosses
    70: 'panda',  # Giant Pandas
    71: 'bat animal | fruit bat | flying fox | bat cave | bat flying | bat wildlife | bat mammal | bat night',  # Bats
    72: 'cuttlefish | sepia fish',  # Cuttlefish
    73: 'archerfish | archer fish',  # Archerfish
    74: 'shoebill',  # Shoebill Storks
    75: 'quetzal',  # Quetzals
    76: 'proboscis monkey | nose monkey',  # Proboscis Monkeys
    77: 'mudskipper',  # Mudskippers
    78: 'okapi',  # Okapis
    79: 'fossa',  # Fossas
    80: 'aye aye',  # Aye-ayes
    81: 'kakapo',  # Kakapos
    82: 'mandrill',  # Mandrills
    83: 'tapir',  # Tapirs
    84: 'ocelot',  # Ocelots
    85: 'fennec',  # Fennec Foxes
    86: 'wombat',  # Wombats
    87: 'emu',  # Emus
    88: 'saiga',  # Saiga Antelopes
    89: 'binturong | bearcat',  # Binturongs
    90: 'kinkajou',  # Kinkajous
    91: 'porcupine | hedgehog quill',  # Porcupines
}

# Words that mean another animal or a different sense of the name
REJECT = {
    1: ['airplane'],  # Eagles
    10: ['sea'],  # Lions
    14: ['lily', 'butterfly', 'shark'],  # Tigers
    17: ['panda'],  # Polar Bears
    24: ['fennec', 'flying', 'squirrel'],  # Red Foxes
    33: ['sea', 'race', 'carousel', 'riding', 'rider', 'carriage'],  # Wild Horses
    70: ['red'],  # Giant Pandas
    71: ['baseball', 'cricket', 'halloween'],  # Bats
}
