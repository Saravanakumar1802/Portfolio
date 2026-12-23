// CSS animations keep costing style work on every frame, even far outside the
// viewport. Sections that are out of sight carry `data-away`, which pauses
// everything inside them (see index.css).
export function restOffscreen(root) {
  const observer = new IntersectionObserver(
    (entries) => entries.forEach(({ target, isIntersecting }) => target.toggleAttribute('data-away', !isIntersecting)),
    { rootMargin: '10%' },
  )
  root.querySelectorAll(':scope > section').forEach((section) => observer.observe(section))
  return () => observer.disconnect()
}
