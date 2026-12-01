export const colors:Record<string,string>={A:'#288965',B:'#c99b28',C:'#da7138'};
export default function TierBadge({tier}:{tier:string}){return <small style={{borderColor:colors[tier]}}>Tier {tier}</small>}
