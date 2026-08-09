type SliderProps = {
  label: string;
  value: number;
  min?: number;
  max?: number;
  step?: number;
  onChange: (value: number) => void;
};

export function Slider({ label, value, min = 0, max = 1, step = 0.01, onChange }: SliderProps) {
  return (
    <label className="flex flex-col gap-2 rounded-2xl border border-line bg-white p-4">
      <div className="flex items-center justify-between text-sm font-medium text-ink">
        <span>{label}</span>
        <span className="tabular-nums text-slate-500">{value.toFixed(2)}</span>
      </div>
      <input
        aria-label={label}
        type="range"
        min={min}
        max={max}
        step={step}
        value={value}
        onChange={(event) => onChange(Number(event.target.value))}
        className="h-2 w-full cursor-pointer appearance-none rounded-full bg-slate-200 accent-[color:var(--accent)]"
      />
    </label>
  );
}
