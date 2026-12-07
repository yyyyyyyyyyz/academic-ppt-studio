import React, { useEffect, useRef, useState } from "react";

interface SmoothSlideImageProps {
  src?: string | null;
  previewThumbSrc?: string | null;
  fallbackSrc?: string | null;
  slideKey?: string | number;
  alt: string;
  style?: React.CSSProperties;
  className?: string;
}

const DECODED_URL_CACHE = new Set<string>();

export function preloadSlideImage(url?: string | null): void {
  const clean = (url || "").trim();
  if (!clean || DECODED_URL_CACHE.has(clean)) return;
  const img = new Image();
  img.decoding = "async";
  img.onload = () => {
    DECODED_URL_CACHE.add(clean);
  };
  img.src = clean;
}

/**
 * Synchronous-index, zero-flash slide presenter.
 * - Across DIFFERENT slides (`slideKey` changes): never keeps a stale previous slide frame on screen.
 *   Decoded targets swap at 0ms; otherwise lightweight `previewThumbSrc` or direct `target` renders immediately.
 * - Within the SAME slide: holds current frame offscreen until the re-rendered target decodes cleanly.
 */
export const SmoothSlideImage: React.FC<SmoothSlideImageProps> = ({
  src,
  previewThumbSrc,
  fallbackSrc,
  slideKey,
  alt,
  style,
  className,
}) => {
  const target = (src || fallbackSrc || "").trim();
  const thumb = (previewThumbSrc || "").trim();

  const [displayedSrc, setDisplayedSrc] = useState<string>(() => {
    if (target && DECODED_URL_CACHE.has(target)) return target;
    if (thumb) return thumb;
    return target;
  });
  const displayedRef = useRef<string>(displayedSrc);
  displayedRef.current = displayedSrc;
  const prevSlideKeyRef = useRef<string | number | undefined>(slideKey);
  const reqIdRef = useRef<number>(0);

  useEffect(() => {
    const slideChanged = slideKey !== undefined && prevSlideKeyRef.current !== slideKey;
    prevSlideKeyRef.current = slideKey;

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

    if (slideChanged) {
      // Never retain another slide's PNG while switching pages in outline or carousel
      const immediate = thumb || target;
      if (displayedRef.current !== immediate) {
        setDisplayedSrc(immediate);
      }
      if (!thumb) {
        return;
      }
    } else if (thumb && !displayedRef.current) {
      setDisplayedSrc(thumb);
    }

    if (!target) return;
    const reqId = ++reqIdRef.current;
    let cancelled = false;

    const loader = new Image();
    loader.decoding = "async";

    const commit = (finalUrl: string, markDecoded: boolean) => {
      if (cancelled || reqId !== reqIdRef.current) return;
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
      if (cancelled || reqId !== reqIdRef.current) return;
      const fb = (fallbackSrc || thumb || "").trim();
      if (fb && fb !== target) {
        commit(fb, false);
      }
    };

    loader.src = target;

    return () => {
      cancelled = true;
      reqIdRef.current += 1;
      loader.onload = null;
      loader.onerror = null;
      loader.src = "";
    };
  }, [target, thumb, fallbackSrc, slideKey]);

  const effectiveSrc =
    slideKey !== undefined && target && DECODED_URL_CACHE.has(target)
      ? target
      : displayedSrc;

  if (!effectiveSrc) return null;

  return (
    <img
      key={slideKey !== undefined ? `${String(slideKey)}_${effectiveSrc}` : undefined}
      src={effectiveSrc}
      alt={alt}
      className={className}
      decoding="async"
      onLoad={() => {
        if (effectiveSrc === target && target) DECODED_URL_CACHE.add(target);
      }}
      style={{
        display: "block",
        width: "100%",
        height: "100%",
        objectFit: "contain",
        ...style,
      }}
    />
  );
};
