export function formatRelativeTime(isoString: string | null): string {
  if (!isoString) return "尚未同步";
  const date = new Date(isoString);
  const diffSec = Math.max(0, Math.floor((Date.now() - date.getTime()) / 1000));
  if (diffSec < 60) return "刚刚";
  const diffMin = Math.floor(diffSec / 60);
  if (diffMin < 60) return `${diffMin} 分钟前`;
  const diffHour = Math.floor(diffMin / 60);
  if (diffHour < 24) return `${diffHour} 小时前`;
  const diffDay = Math.floor(diffHour / 24);
  if (diffDay < 7) return `${diffDay} 天前`;
  return date.toLocaleDateString("zh-CN", { month: "short", day: "numeric" });
}

export function getScoreStyle(score: number): {
  badge: string;
  label: string;
} {
  if (score >= 90) {
    return {
      badge: "bg-indigo-500/15 text-indigo-400 border-indigo-500/35 ring-1 ring-indigo-500/20",
      label: "Alpha",
    };
  }
  if (score >= 80) {
    return {
      badge: "bg-emerald-500/12 text-emerald-400 border-emerald-500/30",
      label: "高信号",
    };
  }
  if (score >= 68) {
    return {
      badge: "bg-amber-500/12 text-amber-400 border-amber-500/25",
      label: "值得看",
    };
  }
  return {
    badge: "bg-zinc-500/10 text-zinc-400 border-zinc-500/20",
    label: "常规",
  };
}

export function getSentimentBadge(sentiment: string): { label: string; cls: string } {
  switch (sentiment) {
    case "breakthrough":
      return { label: "前沿突破", cls: "text-indigo-400 bg-indigo-500/10 border-indigo-500/25" };
    case "bullish":
      return { label: "正向动能", cls: "text-emerald-400 bg-emerald-500/10 border-emerald-500/25" };
    case "cautious":
      return { label: "风险提示", cls: "text-rose-400 bg-rose-500/10 border-rose-500/25" };
    default:
      return { label: "客观中性", cls: "text-zinc-400 bg-zinc-500/10 border-zinc-500/20" };
  }
}
