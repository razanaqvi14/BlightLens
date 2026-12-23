import type { ClassKey } from "./model";

export interface Condition {
  key: ClassKey;
  slug: string;
  name: string;
  short: string;
  summary: string;
  cause: string;
  metaDescription: string;
  /** Short strings for the side-by-side comparison. */
  compare: { spots: string; edges: string; where: string; weather: string; pace: string };
  symptoms: string[];
  look: string;
  causes: string[];
  conditions: string[];
  prevention: string[];
  management: string[];
  lookalikes: string;
  sources: { label: string; href: string }[];
}

export const CONDITIONS: Record<ClassKey, Condition> = {
  early_blight: {
    key: "early_blight",
    slug: "early-blight",
    name: "Early blight",
    short: "Dry brown spots with target-like rings, usually on older leaves first.",
    summary:
      "Early blight is a fungal disease that mostly affects ageing or stressed foliage. It thins the canopy gradually and can reduce tuber size when leaves are lost early.",
    cause: "Alternaria solani, a fungus",
    metaDescription:
      "How to recognise potato early blight: ringed brown spots on older leaves, what causes it, which conditions favour it, and general prevention and management.",
    compare: {
      spots: "Dark brown, dry, with concentric rings",
      edges: "Often angular, held in by large leaf veins",
      where: "Older, lower leaves first",
      weather: "Alternating wet and dry periods",
      pace: "Gradual, over weeks",
    },
    symptoms: [
      "Small, dark brown spots that appear first on the lower, older leaves.",
      "Rings of dark and light tan tissue inside larger spots, like a target.",
      "Yellowing around the spots, and later of the whole leaf.",
      "Dry, slightly sunken patches on tubers in some cases.",
    ],
    look: "Look for the rings. A spot with several clear concentric rings, stopped at a leaf vein, is the most typical sign.",
    causes: [
      "The fungus survives between seasons in infected plant debris, soil, tubers and related host plants.",
      "Spores reach the lower leaves by wind and splashing water.",
    ],
    conditions: [
      "Alternating wet and dry periods, including dew and overhead irrigation.",
      "Moderate to warm temperatures. Infection is possible from about 5 to 30 °C, with an optimum near 20 °C.",
      "Plants that are mature, short of nutrients, or stressed in other ways.",
    ],
    prevention: [
      "Rotate potatoes with crops that are not related to them.",
      "Remove or bury infected debris after harvest, and control volunteer potatoes.",
      "Keep plants evenly watered and fed so that leaves do not age early.",
      "Water early in the day, at the base where possible, so that leaves dry quickly.",
    ],
    management: [
      "Inspect the lower canopy every week once plants begin to flower.",
      "Let tubers mature fully and handle them gently, because wounds let the fungus in.",
      "Where fungicides are used, choose locally registered products and follow the label. A local adviser can say whether treatment is worthwhile.",
    ],
    lookalikes:
      "Brown spot, caused by a related fungus, makes smaller spots without clear rings. Nutrient shortages can also brown older leaves. The model does not know either of these.",
    sources: [
      {
        label: "NDSU Extension: Early Blight in Potato (PP1892)",
        href: "https://www.ndsu.edu/agriculture/ag-hub/publications/early-blight-potato",
      },
      {
        label: "UMass Extension: Solanaceous, Early Blight",
        href: "https://www.umass.edu/agriculture-food-environment/vegetable/fact-sheets/solanaceous-early-blight",
      },
    ],
  },
  late_blight: {
    key: "late_blight",
    slug: "late-blight",
    name: "Late blight",
    short: "Fast-spreading, dark, greasy-looking patches that favour wet weather.",
    summary:
      "Late blight is the more urgent of the two diseases. In wet weather it can move through a field quickly and also rots tubers. It was behind the Irish famine of the 1840s.",
    cause: "Phytophthora infestans, an oomycete (water mould)",
    metaDescription:
      "How to recognise potato late blight: water-soaked, greasy-looking patches that spread fast in wet weather, plus general prevention and what to do next.",
    compare: {
      spots: "Water-soaked, then large, dark and greasy-looking",
      edges: "Irregular, often with a pale green margin",
      where: "Leaves and stems, at any plant age",
      weather: "Long wet, humid spells with moderate temperatures",
      pace: "Fast, within days in wet weather",
    },
    symptoms: [
      "Small, light to dark green, water-soaked spots, often on lower leaves first.",
      "Spots that grow quickly into large, dark brown or black patches that can look greasy.",
      "White, fuzzy growth on the underside of patches in humid conditions.",
      "Brown to purple patches on tubers, with dry, reddish-brown rot beneath the skin.",
    ],
    look: "Turn the leaf over in the early morning. White fuzz around the edge of a dark patch strongly suggests late blight.",
    causes: [
      "The pathogen survives in infected seed tubers, cull piles and volunteer plants.",
      "Its spores travel on wind and rain, so an outbreak nearby puts healthy fields at risk.",
    ],
    conditions: [
      "Wet weather, high humidity and frequent rain.",
      "Moderate temperatures, roughly 15 to 27 °C.",
      "Dense foliage that stays wet for many hours.",
    ],
    prevention: [
      "Plant seed tubers that are certified or known to be free of late blight.",
      "Destroy cull piles and volunteer potatoes before the season starts.",
      "Control nightshade weeds, which can carry the disease.",
      "Follow regional late blight alerts, and check fields often in wet weather.",
    ],
    management: [
      "Contact an agricultural extension office quickly if you suspect late blight. In many regions neighbours need to be warned.",
      "Remove and destroy affected plants in small plantings. Do not leave them in an open pile.",
      "Fungicides protect best before infection. Use locally registered products, follow the label, and ask an adviser about rotation between product groups.",
      "Let infected foliage die back completely before harvest to protect the tubers.",
    ],
    lookalikes:
      "Frost damage, grey mould and advanced early blight can look similar. A laboratory or an extension specialist can confirm late blight from a leaf sample.",
    sources: [
      {
        label: "NDSU Extension: Late Blight in Potato",
        href: "https://www.ndsu.edu/agriculture/extension/publications/late-blight-potato",
      },
      {
        label: "University of Maine Extension: Potato Late Blight (Bulletin 2441)",
        href: "https://extension.umaine.edu/publications/2441e/",
      },
      {
        label: "Utah State University Extension: Late Blight",
        href: "https://extension.usu.edu/vegetableguide/potato/late-blight.php",
      },
    ],
  },
  healthy: {
    key: "healthy",
    slug: "healthy",
    name: "Healthy",
    short: "Even green colour with no spots, rings or water-soaked patches.",
    summary:
      "A healthy potato leaf is evenly green, firm, and free of spots. Knowing what normal looks like makes early changes much easier to notice.",
    cause: "No disease visible to the model",
    metaDescription:
      "What a healthy potato leaf looks like, how to keep plants healthy, and why a healthy result from an image model still deserves regular field checks.",
    compare: {
      spots: "None",
      edges: "Smooth, intact leaf margins",
      where: "The whole canopy looks even",
      weather: "Good airflow and steady moisture",
      pace: "Not applicable",
    },
    symptoms: [
      "Even mid-green to dark-green leaflets.",
      "Clear veins with no yellow, brown or black areas around them.",
      "Firm, flat or gently folded leaflets with intact edges.",
      "A clean underside without fuzz or powder.",
    ],
    look: "Compare young and old leaves on the same plant. Some yellowing of the oldest leaves late in the season is normal ageing.",
    causes: [
      "Clean seed tubers, balanced nutrition and steady soil moisture.",
      "Good airflow, so that leaves dry quickly after rain or dew.",
    ],
    conditions: [
      "Disease pressure can change within days when the weather turns wet.",
      "A plant can be infected before any symptom is visible.",
    ],
    prevention: [
      "Walk the crop at least once a week, and more often in wet weather.",
      "Check leaf undersides and the lower canopy, not only the top.",
      "Rotate crops and remove volunteer potatoes.",
      "Avoid watering late in the day.",
    ],
    management: [
      "No treatment is suggested by a healthy result.",
      "Photograph several leaves from different plants instead of relying on one.",
      "If a plant looks unwell but the model says healthy, trust what you see and ask a specialist.",
    ],
    lookalikes:
      "Viruses, insect damage and nutrient shortages are outside the model's three classes. It may call such a leaf healthy.",
    sources: [
      {
        label: "NDSU Extension: Late Blight in Potato (scouting and prevention)",
        href: "https://www.ndsu.edu/agriculture/extension/publications/late-blight-potato",
      },
    ],
  },
};

export const CONDITION_LIST = [CONDITIONS.early_blight, CONDITIONS.late_blight, CONDITIONS.healthy];
