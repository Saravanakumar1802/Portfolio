import caret from '../../assets/brand/caret.webp'
import mark from '../../assets/brand/mark.webp'

// The site's mark, S | <, cut through a metal key cap and lit from inside
// (path-traced: scripts/brand). The second picture has the cursor dark; showing
// it for half a second at a time makes the cursor blink.
export default function Logo({ className = '' }) {
  return (
    <span className={`logo ${className}`} aria-hidden="true">
      <img src={mark} alt="" width="48" height="48" decoding="async" />
      <img src={caret} alt="" width="48" height="48" decoding="async" className="logo-dark" />
    </span>
  )
}
