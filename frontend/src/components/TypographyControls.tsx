import { FONT_LABELS, RANGES, type FontFamily, type Orientation, type Settings, type Theme } from "@/lib/settings";

interface Props {
  value: Settings;
  onChange: (patch: Partial<Settings>) => void;
}

function Range({
  id,
  label,
  value,
  range,
  unit,
  onChange,
}: {
  id: string;
  label: string;
  value: number;
  range: { min: number; max: number; step: number };
  unit?: string;
  onChange: (n: number) => void;
}) {
  return (
    <div className="field">
      <label htmlFor={id}>
        {label}: <output htmlFor={id}>{Number(value.toFixed(2))}{unit}</output>
      </label>
      <input id={id} type="range" min={range.min} max={range.max} step={range.step} value={value} onChange={(e) => onChange(Number(e.target.value))} />
    </div>
  );
}

export function TypographyControls({ value, onChange }: Props) {
  return (
    <div>
      <div className="field">
        <label htmlFor="font_family">Font</label>
        <select id="font_family" value={value.font_family} onChange={(e) => onChange({ font_family: e.target.value as FontFamily })}>
          {(Object.keys(FONT_LABELS) as FontFamily[]).map((key) => (
            <option key={key} value={key}>
              {FONT_LABELS[key]}
            </option>
          ))}
        </select>
      </div>
      <Range id="font_size" label="Text size" unit=" px" value={value.font_size} range={RANGES.font_size} onChange={(n) => onChange({ font_size: n })} />
      <Range id="line_height" label="Line spacing" value={value.line_height} range={RANGES.line_height} onChange={(n) => onChange({ line_height: n })} />
      <Range id="letter_spacing" label="Letter spacing" unit=" em" value={value.letter_spacing} range={RANGES.letter_spacing} onChange={(n) => onChange({ letter_spacing: n })} />
      <div className="field">
        <label htmlFor="theme">Theme</label>
        <select id="theme" value={value.theme} onChange={(e) => onChange({ theme: e.target.value as Theme })}>
          <option value="system">Match my device</option>
          <option value="light">Light</option>
          <option value="dark">Dark</option>
        </select>
      </div>
      <div className="field">
        <label htmlFor="orientation">Screen orientation</label>
        <select id="orientation" value={value.orientation} onChange={(e) => onChange({ orientation: e.target.value as Orientation })}>
          <option value="auto">Automatic</option>
          <option value="portrait">Portrait</option>
          <option value="landscape">Landscape</option>
        </select>
      </div>
    </div>
  );
}
