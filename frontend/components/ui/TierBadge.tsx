export const colors: Record<string, string> = { A: '#387164', B: '#84754d', C: '#a45f45' };
export function tierColor(tier: string) { return colors[tier] ?? '#747b76'; }
export default function TierBadge({ tier }: { tier: string }) {
  return <span className="tier"><i style={{ borderColor: tierColor(tier) }}/>Tier {tier}</span>;
}
