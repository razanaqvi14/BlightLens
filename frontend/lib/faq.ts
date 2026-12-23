import { model } from "./model";
import { percent } from "./utils";

export const FAQ = [
  {
    question: "Which plants and diseases can BlightLens recognise?",
    answer:
      "Only potato leaves, and only three classes: early blight, late blight and healthy. It always picks one of these three. A tomato leaf, a virus or insect damage will still get one of the three labels, and that label will be wrong.",
  },
  {
    question: "How accurate is it?",
    answer: `On ${model.metrics.per_class.early_blight.support + model.metrics.per_class.late_blight.support + model.metrics.per_class.healthy.support} test photos of leaves the model had never seen, it was right ${percent(model.metrics.accuracy)} of the time. Those photos were taken under controlled conditions on plain backgrounds. Expect lower accuracy on photos from a field.`,
  },
  {
    question: "What does the confidence score mean?",
    answer: `It is the share of the model's total score that went to its top class. It is not the probability that your plant is sick. Below ${percent(model.uncertainty.threshold, 0)} the app says that the model is unsure instead of naming a condition.`,
  },
  {
    question: "How should I take the photo?",
    answer:
      "Pick one leaf, lay it on a plain surface, and fill most of the frame with it. Use soft daylight, avoid shadows and flash, and tap the leaf so that it is in focus. Keep it in the centre, because only the central square is analysed.",
  },
  {
    question: "Is my photo stored?",
    answer:
      "No. The photo is processed in memory and discarded after the analysis. The server keeps only the result, such as the class, the score and the image size, for a limited time and without any link to you.",
  },
  {
    question: "Why does the first analysis sometimes take a minute?",
    answer:
      "The analysis server runs on free hosting and goes to sleep when nobody uses it. Opening the analysis page wakes it up. After that, results take a moment.",
  },
  {
    question: "Can I decide on a treatment from the result?",
    answer:
      "Please do not. Treat the result as a hint about what to check next. Confirm it in the field or with an agricultural extension specialist before you treat, harvest or destroy a crop.",
  },
];
