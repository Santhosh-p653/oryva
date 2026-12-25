import { previewStyle, SAMPLE_TEXT, type Language, type Settings } from "@/lib/settings";

type Props = Pick<Settings, "font_family" | "font_size" | "line_height" | "letter_spacing"> & { language: Language };

/** Live preview of reading typography. The lang attribute lets screen readers pick the right voice. */
export function TypographyPreview({ language, ...typography }: Props) {
  return (
    <section aria-labelledby="preview-title" className="preview">
      <h2 id="preview-title">Preview</h2>
      <p data-testid="preview-text" lang={language} style={previewStyle(typography)}>
        {SAMPLE_TEXT[language]}
      </p>
    </section>
  );
}
