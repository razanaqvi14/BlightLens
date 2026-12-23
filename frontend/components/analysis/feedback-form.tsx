"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import Link from "next/link";
import { useState } from "react";
import { useForm, useWatch } from "react-hook-form";
import { z } from "zod";
import { Button } from "@/components/ui/button";
import { ApiError, sendFeedback } from "@/lib/api";

const schema = z.object({
  rating: z.enum(["correct", "incorrect", "unsure"], { error: "Please choose an answer." }),
  reported_class: z.string(),
  comment: z.string().trim().max(500, "Please keep it under 500 characters."),
  consent: z.literal(true, { error: "Please confirm, or skip the feedback." }),
});
type Values = z.infer<typeof schema>;

const RATINGS = [
  { value: "correct", label: "Yes, it matches" },
  { value: "incorrect", label: "No, it is wrong" },
  { value: "unsure", label: "I cannot tell" },
] as const;

export function FeedbackForm({ predictionId }: { predictionId: string }) {
  const [sent, setSent] = useState(false);
  const {
    register,
    handleSubmit,
    control,
    setError,
    formState: { errors, isSubmitting },
  } = useForm<Values>({
    resolver: zodResolver(schema),
    defaultValues: { reported_class: "", comment: "" },
  });
  const rating = useWatch({ control, name: "rating" });

  const submit = handleSubmit(async (values) => {
    try {
      await sendFeedback({
        prediction_id: predictionId,
        rating: values.rating,
        reported_class: values.rating === "incorrect" ? values.reported_class || null : null,
        comment: values.comment || null,
        consent: true,
      });
      setSent(true);
    } catch (error) {
      const message = error instanceof ApiError ? error.message : "Your feedback was not sent.";
      setError("root", { message });
    }
  });

  if (sent) {
    return (
      <p role="status" className="rounded-md bg-mist px-4 py-3">
        Thank you. Your feedback was saved and helps to find the model&apos;s weak spots.
      </p>
    );
  }

  return (
    <form onSubmit={submit} noValidate className="max-w-xl space-y-5">
      <fieldset aria-describedby={errors.rating ? "rating-error" : undefined}>
        <legend className="font-semibold">Does this match what you see on the plant?</legend>
        <div className="mt-3 flex flex-wrap gap-2.5">
          {RATINGS.map(({ value, label }) => (
            <label
              key={value}
              className="flex min-h-11 cursor-pointer items-center gap-2.5 rounded-md border border-line-strong px-4 has-checked:border-forest has-checked:bg-mist has-focus-visible:outline-3 has-focus-visible:outline-offset-2 has-focus-visible:outline-plum"
            >
              <input
                type="radio"
                value={value}
                className="size-4 accent-forest"
                {...register("rating")}
              />
              {label}
            </label>
          ))}
        </div>
        {errors.rating && (
          <p id="rating-error" role="alert" className="mt-2 text-clay">
            {errors.rating.message}
          </p>
        )}
      </fieldset>
      {rating === "incorrect" && (
        <label className="block">
          <span className="font-semibold">What is it really? (optional)</span>
          <select
            className="mt-2 block h-11 w-full rounded-md border border-line-strong bg-surface px-3"
            {...register("reported_class")}
          >
            <option value="">I do not know</option>
            <option value="early_blight">Early blight</option>
            <option value="late_blight">Late blight</option>
            <option value="healthy">Healthy</option>
            <option value="other">Something else</option>
          </select>
        </label>
      )}
      <label className="block">
        <span className="font-semibold">Comment (optional)</span>
        <textarea
          rows={3}
          maxLength={500}
          className="mt-2 block w-full rounded-md border border-line-strong bg-surface px-3 py-2"
          {...register("comment")}
        />
        <span className="text-[0.95rem] text-ink-soft">
          Please do not include personal details.
        </span>
      </label>
      <div>
        <label className="flex items-start gap-3">
          <input
            type="checkbox"
            className="mt-1 size-5 shrink-0 accent-forest"
            {...register("consent")}
          />
          <span>
            I agree that this feedback is stored with the anonymous result, as described in the{" "}
            <Link href="/privacy/" className="prose-link">
              privacy notice
            </Link>
            .
          </span>
        </label>
        {errors.consent && (
          <p role="alert" className="mt-2 text-clay">
            {errors.consent.message}
          </p>
        )}
      </div>
      {errors.root && (
        <p role="alert" className="text-clay">
          {errors.root.message}
        </p>
      )}
      <Button type="submit" variant="outline" disabled={isSubmitting}>
        {isSubmitting ? "Sending" : "Send feedback"}
      </Button>
    </form>
  );
}
