/* English subtitles translated from the Japanese CD-DA. Times in tenths
 * of a second from each track's start, with at most 30 chars per row. */
typedef struct {
  u16 start, end;
  const char *text;
} StoryCue;

static const StoryCue story6[] = {
  {34, 58, "Long ago, the Dark World,"},
  {58, 79, "Earth and the Dream World"},
  {79, 99, "were locked in endless war."},
  {99, 134, "God sent a giant among them."},
  {142, 165, "With its tremendous power,"},
  {165, 196, "the giant began to destroy\nall three worlds."},
  {0, 0, 0}
};

static const StoryCue story7[] = {
  {10, 39, "The rulers of all three worlds\nlaid down their arms."},
  {39, 59, "Together they chose two heroes"},
  {59, 79, "to face the giant."},
  {0, 0, 0}
};

static const StoryCue story8[] = {
  {135, 164, "The heroes slew the giant"},
  {164, 187, "and saved all three worlds."},
  {192, 220, "One hero carried a sword"},
  {220, 242, "called Valis."},
  {245, 281, "The other wielded Leethus."},
  {0, 0, 0}
};

static const StoryCue story9[] = {
  {3, 24, "Lucia, how long until"},
  {24, 50, "the Dark World perishes?"},
  {54, 77, "In six months, the Void"},
  {77, 102, "will have swallowed it all."},
  {105, 130, "We must move to Earth"},
  {130, 155, "or the Dream World."},
  {157, 177, "Any other ideas, Lada?"},
  {178, 205, "Glames, if all our people"},
  {205, 232, "move to either world,"},
  {234, 257, "war is inevitable."},
  {258, 273, "Lada..."},
  {275, 300, "All life has evolved"},
  {300, 330, "because the strong have\ntrampled the weak."},
  {332, 364, "Isn't that God's will?"},
  {371, 386, "Glames!"},
  {389, 415, "All living things must die\nsomeday."},
  {416, 437, "So must the Dark World."},
  {438, 455, "What a waste of time."},
  {457, 473, "Enough!"},
  {474, 500, "I rule the Dark World now."},
  {0, 0, 0}
};

static const StoryCue story10[] = {
  {4, 33, "Does anyone object?"},
  {116, 136, "I thought not."},
  {138, 150, "Rei!"},
  {151, 162, "Yes?"},
  {163, 191, "Of all the people on Earth"},
  {191, 208, "and in the Dream World,"},
  {208, 229, "only one woman can stop us."},
  {229, 251, "She slew Rogles and Megas."},
  {251, 272, "You mean Yuko,"},
  {272, 292, "the bearer of Valis?"},
  {295, 320, "I want to know more about her."},
  {321, 344, "Summon Rogles from the dead."},
  {345, 371, "He may be of use to us."},
  {396, 423, "So even my sword"},
  {423, 455, "is wary of Valis..."},
  {0, 0, 0}
};

static const StoryCue story11[] = {
  {3, 21, "Lady Cham!"},
  {29, 67, "Lord Lada is dead!\nIt was Glames' doing."},
  {78, 96, "My father?!"},
  {102, 128, "He left a message for you."},
  {129, 167, "Go to Earth. Unleash the true\npower of the Sword of Valis."},
  {170, 200, "Lady Cham, Glames' troops\nwill be here soon!"},
  {214, 241, "You must hurry to Earth!"},
  {252, 275, "We go to war"},
  {275, 313, "to protect every life\nin the Dark World!"},
  {314, 336, "Our cause is just!"},
  {338, 372, "First we claim the Dream World\nas our own!"},
  {376, 414, "Pledge your lives to me!"},
  {480, 511, "So this is the Valis warrior."},
  {0, 0, 0}
};

static const StoryCue story12[] = {
  {2, 15, "The Dark World..."},
  {15, 30, "swallowed by the Void?!"},
  {30, 42, "Yes."},
  {49, 77, "So that's why you wanted\nmy Sword of Valis..."},
  {80, 117, "I needed its power,\nno matter what."},
  {126, 163, "A legend from the Dark World\ntells of two heroes."},
  {172, 198, "One of them wielded Valis,"},
  {199, 220, "the sword you now carry."},
  {225, 255, "The other wielded Leethus."},
  {269, 288, "And now..."},
  {289, 312, "Glames has Leethus."},
  {318, 339, "Who is Glames?"},
  {340, 361, "He's the new king\nof the Dark World."},
  {366, 387, "Glames wants our people"},
  {387, 410, "to settle on Earth\nand in the Dream World."},
  {412, 428, "But if they do..."},
  {429, 460, "what will happen to everyone\nwho lives there now?"},
  {461, 485, "He plans to kill them all!"},
  {490, 519, "By now, his army is tearing\nthe Dream World apart."},
  {0, 0, 0}
};

static const StoryCue *const chapters[] = {
  story6, story7, story8, story9, story10, story11, story12
};
