# Images

- Meaningful images have `alt` text that describes them; decorative ones have `alt=""`.
  `images_without_alt` lists images with no `alt` attribute at all.
- File size fits the display size; flag content images over about 200 KB (check with a HEAD request).
- WebP or AVIF instead of JPEG and PNG for photos (`legacy_format`). Logos and icons: SVG.
- `width` and `height`, or CSS aspect ratio, so the layout does not jump (`without_dimensions`
  counts missing attributes; confirm with CLS before calling it a fail).
- `loading="lazy"` below the fold, never on the largest above the fold image.
- Responsive `srcset` for large images.
- Descriptive file names, and product or location images reachable in HTML, not only CSS backgrounds.
