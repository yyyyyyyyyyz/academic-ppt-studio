import React, { useEffect, useRef, useState } from "react";

interface SmoothSlideImageProps {
  src?: string | null;
  previewThumbSrc?: string | null;
  fallbackSrc?: string | null;
  alt: string;
  style?: React.CSSProperties;
  className?: string;
}

const DECODED_URL_CACHE = new Set<string>();

/**
 * Synchronous-index, zero-flash, zero-progressive-tearing slide presenter.
 * - If full-HD `src` is already decoded in memory: swaps atomically at 0ms.
 * - Otherwise if a lightweight `previewThumbSrc` (same slide!) exists: shows that exact slide
 *   immediately (eliminating off-by-one lag and half-streamed PNG clipping) and upgrades to
 *   full-HD `src` once fully decoded.
 */
export const SmoothSlideImage: React.FC<SmoothSlideImageProps> = ({
  src,
  previewThumbSrc,
  fallbackSrc,
  alt,
  style,
  className,
}) => {
  const initialTarget = (src || fallbackSrc || "").trim();
  const initialThumb = (previewThumbSrc || "").trim();
  const [displayedSrc, setDisplayedSrc] = useState<string>(() => {
    if (initialTarget && DECODED_URL_CACHE.has(initialTarget)) return initialTarget;
    if (initialThumb) return initialThumb;
    return initialTarget;
  });
  const displayedRef = useRef<string>(displayedSrc);
  displayedRef.current = displayedSrc;
  const reqIdRef = useRef<number>(0);

  useEffect(() => {
    const target = (src || fallbackSrc || "").trim();
    const thumb = (previewThumbSrc || "").trim();
    if (!target && !thumb) {
      setDisplayedSrc("");
      return;
    }

    if (target && DECODED_URL_CACHE.has(target)) {
      if (displayedRef.current !== target) {
        setDisplayedSrc(target);
      }
      return;
    }

    // Immediately show exact current slide's lightweight thumbnail (zero off-by-one mismatch!)
    if (thumb && displayedRef.current !== thumb) {
      setDisplayedSrc(thumb);
    }

    if (!target) return;
    const reqId = ++reqIdRef.current;

    const loader = new Image();
    loader.decoding = "async";

    const commit = (finalUrl: string, markDecoded: boolean) => {
      if (reqId !== reqIdRef.current) return;
      if (markDecoded) DECODED_URL_CACHE.add(finalUrl);
      setDisplayedSrc(finalUrl);
    };

    loader.onload = () => {
      if (typeof loader.decode === "function") {
        loader
          .decode()
          .then(() => commit(target, true))
          .catch(() => commit(target, true));
      } else {
        commit(target, true);
      }
    };

    loader.onerror = () => {
      if (reqId !== reqIdRef.current) return;
      const fb = (fallbackSrc || thumb || "").trim();
      if (fb && fb !== target) {
        commit(fb, false);
      }
    };

    loader.src = target;
  }, [src, previewThumbSrc, fallbackSrc]);

  if (!displayedSrc) return null;

  return (
    <img
      src={displayedSrc}
      alt={alt}
      className={className}
      decoding="async"
      style={{
        display: "block",
        ...style,
      }}
    />
  );
};
