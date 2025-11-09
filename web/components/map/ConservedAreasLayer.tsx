"use client";

import { useEffect } from "react";
import { Layer, Source, useMap } from "react-map-gl/mapbox";

interface ConservedAreasLayerProps {
  visible: boolean;
}

export function ConservedAreasLayer({ visible }: ConservedAreasLayerProps) {
  const { current: map } = useMap();

  // Debug logging with detailed URL information
  useEffect(() => {
    if (!map || !visible) return;

    const tilesetUrl = "mapbox://sohelshekh12.conserved-area-tiles";
    console.log("🗺️ ConservedAreasLayer mounted");
    console.log("📍 Tileset URL:", tilesetUrl);
    console.log("🔍 Expected source-layer name: conserved_area");

    const handleSourceData = (e: mapboxgl.MapSourceDataEvent) => {
      if (e.sourceId === "conserved-areas") {
        console.log("✅ Conserved areas source data loaded:", {
          sourceId: e.sourceId,
          isSourceLoaded: e.isSourceLoaded,
          tile: e.tile,
        });
        const source = map.getSource("conserved-areas");
        if (source) {
          console.log("📦 Source loaded successfully");
        }
      }
    };

    const handleError = (e: mapboxgl.ErrorEvent) => {
      if (e.error?.message?.includes("conserved-area")) {
        console.error("❌ Conserved areas error:", {
          message: e.error.message,
          url: tilesetUrl,
          suggestion:
            "Verify tileset exists in Mapbox Studio at https://studio.mapbox.com/tilesets/",
        });
      }
    };

    map.on("sourcedata", handleSourceData);
    map.on("error", handleError);

    // Check source after delay
    setTimeout(() => {
      const source = map.getSource("conserved-areas");
      if (source) {
        console.log("✅ Source registered:", source);
      } else {
        console.warn(
          "⚠️ Source not found - tileset may not exist or URL is incorrect"
        );
        console.log("💡 Try these steps:");
        console.log("   1. Visit https://studio.mapbox.com/tilesets/");
        console.log("   2. Find your conserved areas tileset");
        console.log("   3. Copy the exact Tileset ID");
        console.log("   4. Update the URL in ConservedAreasLayer.tsx");
      }
    }, 2000);

    return () => {
      map.off("sourcedata", handleSourceData);
      map.off("error", handleError);
    };
  }, [map, visible]);

  if (!visible) return null;

  // Use published tileset format with your tileset ID
  const tilesetUrl = "mapbox://sohelshekh12.conserved-area-tiles";

  return (
    <Source id="conserved-areas" type="vector" url={tilesetUrl}>
      <Layer
        id="conserved-areas-fill"
        type="fill"
        source-layer="conserved_area"
        paint={{
          "fill-color": "#10b981", // emerald-500 for protected areas
          "fill-opacity": 0.3,
          "fill-outline-color": "#059669", // emerald-600
        }}
        minzoom={0}
        maxzoom={22}
      />
      <Layer
        id="conserved-areas-line"
        type="line"
        source-layer="conserved_area"
        paint={{
          "line-color": "#059669", // emerald-600
          "line-width": 1.5,
          "line-opacity": 0.6,
        }}
        minzoom={0}
        maxzoom={22}
      />
    </Source>
  );
}
