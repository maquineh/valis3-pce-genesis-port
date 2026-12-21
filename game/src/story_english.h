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

static const StoryCue story13[] = {
  {45, 61, "Are you Rogles, the one"},
  {61, 81, "Yuko defeated with Valis?"},
  {86, 98, "I am."},
  {107, 139, "What do you say? Join me,"},
  {139, 178, "and you can fight Yuko again."},
  {187, 208, "I have one question."},
  {217, 232, "What is it?"},
  {241, 273, "Lord Glames, what is it\nyou truly seek?"},
  {277, 299, "Surely you aren't doing this"},
  {299, 322, "for the people of Dark World."},
  {350, 370, "So you've seen through me."},
  {373, 390, "You're right."},
  {390, 425, "I want the sword of Valis."},
  {426, 455, "I already wield Leethus."},
  {455, 483, "With both swords in my hands,\nI can fight God."},
  {485, 515, "How dare he put us to the test"},
  {515, 551, "with that other dimension?\nI'll never forgive him!"},
  {0, 0, 0}
};

static const StoryCue story14[] = {
  {10, 46, "As it stands, your Valis sword"},
  {46, 76, "is no match for Glames."},
  {85, 136, "But if I unleash the true\npower of Valis,"},
  {140, 169, "you and the sword"},
  {169, 195, "must return to God."},
  {200, 225, "Are you prepared for that?"},
  {229, 239, "Yes!"},
  {243, 263, "Even if it costs me my life,"},
  {264, 289, "if it means defeating Glames!"},
  {0, 0, 0}
};

static const StoryCue story15[] = {
  {107, 136, "So she's unleashed\nits true power."},
  {144, 187, "Is Leethus calling out\nto the sword of Valis?"},
  {201, 235, "Yuko, go to Glames."},
  {244, 287, "And overcome God's trial!"},
  {0, 0, 0}
};

static const StoryCue story16[] = {
  {27, 60, "Lord Glames!\nYou summoned me?"},
  {66, 105, "Yuko has entered Dark World\nwith the sword of Valis."},
  {112, 130, "Be on your guard."},
  {134, 176, "Lord Glames, I swear I'll\nbring you Yuko's head."},
  {180, 207, "I expect great things of you."},
  {231, 254, "What if she kills you first?"},
  {260, 286, "I know how Yuko fights."},
  {291, 309, "I'm serious."},
  {314, 330, "Of course!"},
  {332, 352, "Warriors of Dark World"},
  {352, 372, "never taste defeat!"},
  {377, 401, "I look forward to it."},
  {0, 0, 0}
};

static const StoryCue story17[] = {
  {72, 107, "Is this really the city\nthat was once so peaceful?"},
  {114, 140, "That's Glames' tower!"},
  {149, 168, "He must be there."},
  {185, 207, "Sister..."},
  {210, 238, "The final battle is here\nat last."},
  {252, 265, "Glames!"},
  {268, 292, "I'll never forgive you!"},
  {298, 339, "I can hear the grief and rage\nof all those who died!"},
  {346, 364, "Yuko has arrived."},
  {368, 384, "I know."},
  {390, 430, "Read my fortune. Who will win,\nYuko or me?"},
  {440, 450, "Yes, my lord."},
  {458, 488, "No. Forget it."},
  {497, 533, "I'll decide my own fate."},
  {0, 0, 0}
};

static const StoryCue *const middle_chapters[] = {
  story13, story14, story15, story16, story17
};

static const StoryCue story18[] = {
  {27, 74, "Someone stronger than me?\nHow interesting."},
  {80, 128, "Yuko...\nWhy do you fight?"},
  {134, 176, "For the sorrow of those\nwho died because of you."},
  {180, 202, "What nonsense."},
  {207, 234, "Everyone dies eventually."},
  {235, 295, "The strong always leave\nthe weak dead in their wake."},
  {301, 351, "And you? How many people\nhave you killed?"},
  {365, 393, "I fought for justice!\nEvery time!"},
  {415, 435, "Very well."},
  {441, 480, "Yuko, I have a favor to ask."},
  {485, 501, "What is it?"},
  {538, 584, "Return the sword Leethus\nto the gods."},
  {592, 640, "This world no longer\nneeds it."},
  {646, 672, "And one more thing..."},
  {673, 721, "Look after the survivors\nof the Dark World."},
  {725, 740, "I will."},
  {0, 0, 0}
};

static const StoryCue story19[] = {
  {1, 23, "Farewell."},
  {109, 132, "It's all over."},
  {136, 157, "Valna. Cham."},
  {160, 173, "Yes?"},
  {178, 216, "We can't stop the Dark World\nfrom vanishing into the void."},
  {218, 245, "Lead the survivors"},
  {248, 285, "and build a new kingdom\nof Vecanti."},
  {291, 333, "A peaceful land,\nwhere there will be no war."},
  {0, 0, 0}
};

static const StoryCue story20[] = {
  {25, 55, "Take care, both of you."},
  {249, 296, "The shattered world\nbegan to heal."},
  {306, 367, "But from that day on,\nno one ever saw Yuko again."},
  {0, 0, 0}
};

static const StoryCue no_captions[] = {
  {0, 0, 0}
};

static const StoryCue *const ending_chapters[] = {
  story18, story19, story20, no_captions
};

static const StoryCue *const chapters[] = {
  story6, story7, story8, story9, story10, story11, story12
};
