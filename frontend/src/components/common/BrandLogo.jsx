import { useId } from "react";
import "../../styles/brand-logo.css";

/**
 * TalensIQ brand
 * ----------------------------------------------------------------------
 * <BrandMark />  the application icon only (T inside an orbit ring, with a
 *                satellite node = "talent + intelligence", and the node
 *                doubles as the tail of a "Q").
 * <BrandLogo />  icon + "TalensIQ" wordmark + tagline. Used in every header
 *                so the identity is identical on all pages.
 *
 * Props (BrandLogo)
 *   size         "sm" | "md" (default) | "lg"
 *   tagline      text under the name (pass "" or showTagline={false} to hide)
 *   showTagline  default true
 *   className    extra class for page-specific spacing
 */

export const BrandMark = ({ size = 40, className = "", title }) => {
  // unique gradient id per instance, so several logos on one page never clash
  const uid = useId().replace(/[^a-zA-Z0-9_-]/g, "");
  const gradientId = `tq-grad-${uid}`;

  return (
    <svg
      className={`tq-mark ${className}`.trim()}
      width={size}
      height={size}
      viewBox="0 0 48 48"
      role={title ? "img" : undefined}
      aria-label={title}
      aria-hidden={title ? undefined : "true"}
      focusable="false"
    >
      <defs>
        <linearGradient
          id={gradientId}
          x1="6"
          y1="2"
          x2="42"
          y2="46"
          gradientUnits="userSpaceOnUse"
        >
          <stop offset="0" stopColor="#ff9a4a" />
          <stop offset="1" stopColor="#e8500a" />
        </linearGradient>
      </defs>

      <rect width="48" height="48" rx="14" fill={`url(#${gradientId})`} />
      <rect
        x=".5"
        y=".5"
        width="47"
        height="47"
        rx="13.5"
        fill="none"
        stroke="#fff"
        strokeOpacity=".2"
      />

      {/* orbit ring */}
      <circle
        cx="24"
        cy="24"
        r="17.2"
        fill="none"
        stroke="#fff"
        strokeOpacity=".5"
        strokeWidth="1.7"
        strokeLinecap="round"
        strokeDasharray="86 22"
        transform="rotate(62 24 24)"
      />

      {/* T */}
      <path
        d="M13.5 15.5h21M24 16v17"
        stroke="#fff"
        strokeWidth="5.4"
        strokeLinecap="round"
        fill="none"
      />

      {/* satellite node (also the tail of the Q) */}
      <g className="tq-mark__node">
        <circle cx="36.2" cy="36.2" r="3.9" fill="#fff" />
        <circle cx="36.2" cy="36.2" r="1.7" fill="#e8500a" />
      </g>
    </svg>
  );
};

const MARK_SIZES = { sm: 34, md: 40, lg: 48 };

const BrandLogo = ({
  size = "md",
  tagline = "AI-Powered Talent Intelligence",
  showTagline = true,
  className = "",
}) => (
  <span className={`tq-logo tq-logo--${size} ${className}`.trim()}>
    <BrandMark size={MARK_SIZES[size] || MARK_SIZES.md} />

    <span className="tq-logo__text">
      <span className="tq-logo__name">
        Talens<b>IQ</b>
      </span>

      {showTagline && tagline ? (
        <small className="tq-logo__tagline">{tagline}</small>
      ) : null}
    </span>
  </span>
);

export default BrandLogo;