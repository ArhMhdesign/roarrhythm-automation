"""
What a clip must show for each topic, by topic index.
"snow leopard | irbis" means the phrase "snow leopard", or "irbis". Singular words.
"bat+cave" means both words anywhere in the description.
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
    9: 'deep sea | deep ocean | jellyfish | underwater',  # Oceans Deep
    10: 'lion | lioness',  # Lions
    11: 'forest',  # Forests
    12: 'octopus',  # Octopuses
    13: 'dragonfly',  # Dragonflies
    14: 'tiger',  # Tigers
    15: 'gorilla',  # Gorillas
    16: 'penguin',  # Penguins
    17: 'polar bear',  # Polar Bears
    18: 'cheetah',  # Cheetahs
    19: 'flamingo',  # Flamingos
    20: 'blue whale',  # Blue Whales
    21: 'sea turtle',  # Sea Turtles
    22: 'snow leopard',  # Snow Leopards
    23: 'owl',  # Owls
    24: 'fox',  # Red Foxes
    25: 'white shark',  # Great White Sharks
    26: 'peacock | peafowl',  # Peacocks
    27: 'zebra',  # Zebras
    28: 'firefly',  # Fireflies
    29: 'giraffe',  # Giraffes
    30: 'kangaroo',  # Kangaroos
    31: 'meerkat | suricate',  # Meerkats
    32: 'crocodile',  # Crocodiles
    33: 'wild horse | mustang | horse',  # Wild Horses
    34: 'jellyfish | medusa',  # Jellyfish
    35: 'puffin',  # Puffins
    36: 'lemur',  # Lemurs
    37: 'sea otter',  # Sea Otters
    38: 'koala',  # Koalas
    39: 'capybara',  # Capybaras
    40: 'manta',  # Manta Rays
    41: 'orangutan | orang utan',  # Orangutans
    42: 'japanese macaque | snow monkey',  # Snow Monkeys
    43: 'macaw | ara parrot',  # Macaws
    44: 'chameleon',  # Chameleons
    45: 'sea lion',  # Sea Lions
    46: 'narwhal',  # Narwhals
    47: 'pangolin',  # Pangolins
    48: 'sun bear | malayan bear',  # Sun Bears
    49: 'komodo',  # Komodo Dragons
    50: 'whale shark',  # Whale Sharks
    51: 'humpback',  # Humpback Whales
    52: 'orca | killer whale',  # Orcas
    53: 'axolotl',  # Axolotls
    54: 'wild dog | painted dog | lycaon',  # African Wild Dogs
    55: 'seahorse | sea horse',  # Seahorses
    56: 'moose',  # Moose
    57: 'jaguar',  # Jaguars
    58: 'hippo | hippopotamus',  # Hippos
    59: 'rhino | rhinoceros',  # Rhinos
    60: 'manatee | dugong | sea cow',  # Manatees
    61: 'monarch',  # Monarch Butterflies
    62: 'wolverine',  # Wolverines
    63: 'mantis shrimp',  # Mantis Shrimp
    64: 'clownfish | anemonefish | clown fish | nemo',  # Clownfish
    65: 'lynx',  # Lynx
    66: 'toucan',  # Toucans
    67: 'golden eagle',  # Golden Eagles
    68: 'spinner dolphin',  # Spinner Dolphins
    69: 'albatross',  # Albatrosses
    70: 'panda',  # Giant Pandas
    71: 'fruit bat | flying fox | bat+cave | bat+mammal | bat+wildlife | bat+flying',  # Bats
    72: 'cuttlefish | sepia fish',  # Cuttlefish
    73: 'archerfish | archer fish',  # Archerfish
    74: 'shoebill',  # Shoebill Storks
    75: 'quetzal',  # Quetzals
    76: 'proboscis monkey',  # Proboscis Monkeys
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
    91: 'porcupine',  # Porcupines
    92: 'leopard',  # Leopards
    93: 'brown bear | grizzly',  # Brown Bears
    94: 'deer | stag | fawn',  # Deer
    95: 'squirrel',  # Squirrels
    96: 'swan',  # Swans
    97: 'frog',  # Frogs
    98: 'camel | dromedary',  # Camels
    99: 'kingfisher',  # Kingfishers
    100: 'pelican',  # Pelicans
    101: 'hedgehog',  # Hedgehogs
    102: 'raccoon | racoon',  # Raccoons
    103: 'seal',  # Seals
    104: 'bison',  # Bison
    105: 'ladybug | ladybird',  # Ladybugs
    106: 'snail',  # Snails
    107: 'spider',  # Spiders
    108: 'stork',  # Storks
    109: 'heron | egret',  # Herons
    110: 'iguana',  # Iguanas
    111: 'tortoise',  # Giant Tortoises
    112: 'chimpanzee | chimp',  # Chimpanzees
    113: 'woodpecker',  # Woodpeckers
    114: 'starfish | sea star',  # Starfish
    115: 'duck | mallard | duckling',  # Ducks
}

# Words that mean another animal, a man-made thing, or animals in distress
REJECT = {
    0: ['caterpillar', 'larva'],
    1: ['owl', 'football', 'flag', 'airplane', 'ray'],
    2: ['wreck'],
    3: ['husky', 'sled', 'dog', 'chamois'],
    4: ['jar', 'candle', 'beeswax'],
    5: ['pool', 'hoop', 'performance', 'show'],
    7: ['reindeer', 'house'],
    8: ['moth'],
    9: ['wreck', 'scuba', 'diver'],
    10: ['sea', 'mountain'],
    11: ['desk'],
    12: ['seafood', 'nakji', 'sushi', 'dish', 'cooking'],
    14: ['lily', 'butterfly', 'shark', 'cage'],
    15: ['cage'],
    17: ['panda'],
    20: ['shark'],
    21: ['freshwater', 'tortoise'],
    23: ['butterfly'],
    24: ['fennec', 'flying', 'squirrel', 'butterfly', 'gray', 'grey', 'eared', 'bat', 'dog'],
    25: ['whale'],
    26: ['butterfly'],
    33: ['sea', 'race', 'carousel', 'riding', 'rider', 'carriage', 'saddle', 'stable', 'racing', 'jockey'],
    41: ['cage'],
    42: ['clothes', 'costume', 'show', 'baboon'],
    47: ['struggling'],
    52: ['performance', 'show'],
    54: ['husky', 'sled', 'wolf'],
    57: ['cage', 'car', 'vehicle', 'engine'],
    61: ['leopard', 'king', 'crown'],
    65: ['spider'],
    70: ['red'],
    71: ['baseball', 'cricket', 'halloween', 'fox'],
    87: ['point'],
    91: ['fish', 'hedgehog'],
    92: ['snow', 'butterfly', 'gecko', 'seal', 'shark', 'clouded'],
    93: ['teddy', 'polar'],
    94: ['christmas', 'santa', 'reindeer'],
    95: ['ground'],
    96: ['ballet', 'pedal'],
    97: ['toy'],
    98: ['cigarette'],
    99: ['beer'],
    101: ['cactus'],
    103: ['lion', 'navy', 'wax'],
    107: ['man', 'lily', 'crab', 'monkey', 'plant'],
    108: ['shoebill', 'baby'],
    111: ['sea'],
    112: ['cage'],
    115: ['rubber', 'toy'],
}
