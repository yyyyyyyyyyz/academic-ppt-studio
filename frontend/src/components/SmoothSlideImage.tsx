import React, { useEffect, useRef, useState } from "react";

interface SmoothSlideImageProps {
  src?: string | null;
  fallbackSrc?: string | null;
  alt: string;
  style?: React.CSSProperties;
  className?: string;
}

/**
 * Zero-flash, zero-scanline-ghosting slide image presenter.
 * Keeps the currently displayed image visible until the incoming `src` is fully loaded
 * & decoded in memory, then swaps atomically.
 */
export const SmoothSlideImage: React.FC<SmoothSlideImageProps> = ({
  src,
  fallbackSrc,
  alt,
  style,
  className,
}) => {
  const [displayedSrc, setDisplayedSrc] = useState<string>(src || fallbackSrc || "");
  const [isSwapping, setIsSwapping] = useState<boolean>(false);
  const reqIdRef = useRef<number>(0);

  useEffect(() => {
    const target = (src || fallbackSrc || "").trim();
    if (!target) {
      setDisplayedSrc("");
      setIsSwapping(false);
      return;
    }
    if (target === displayedSrc) {
      setIsSwapping(false);
      return;
    }

    const reqId = ++reqIdRef.current;
    setIsSwapping(true);

    const loader = new Image();
    loader.decoding = "async";

    const commit = (finalUrl: string) => {
      if (reqId !== reqIdRef.current) return;
      setDisplayedSrc(finalUrl);
      setIsSwapping(false);
    };

    loader.onload = () => {
      if (typeof loader.decode === "function") {
        loader
          .decode()
          .then(() => commit(target))
          .catch(() => commit(target));
      } else {
        commit(target);
      }
    };

    loader.onerror = () => {
      if (reqId !== reqIdRef.current) return;
      if (fallbackSrc && fallbackSrc !== target) {
        const fb = new Image();
        fb.onload = () => commit(fallbackSrc);
        fb.onerror = () => commit(target);
        fb.src = fallbackSrc;
      } else {
        commit(target);
      }
    };

    loader.src = target;
  }, [src, fallbackSrc, displayedSrc]);

  if (!displayedSrc) return null;

  return (
    <img
      src={displayedSrc}
      alt={alt}
      className={className}
      decoding="sync"
      style={{
        display: "block",
        opacity: isSwapping ? 0.96 : 1,
        transition: "opacity 120ms ease",
        ...style,
      }}
    />
  );
};
