"use client";

import { useEffect, useState } from "react";
import { Layer, Source, useMap } from "react-map-gl/mapbox";

interface ConservedAreasLayerProps {
  visible: boolean;
}

export function ConservedAreasLayer({ visible }: ConservedAreasLayerProps) {
  const { current: map } = useMap();
  const [mounted, setMounted] = useState(false);

  // Fix hydration warning - only render on client
  useEffect(() => {
    setMounted(true);
  }, []);

  // Debug logging with detailed URL information
  useEffect(() => {
    if (!map || !visible || !mounted) return;

    const tilesetUrl =
      "mapbox://tileset-source/sohelshekh12/conserved-area-tiles";
    console.log("🗺️ ConservedAreasLayer mounted");
    console.log("📍 Tileset URL:", tilesetUrl);
    console.log("🔍 Expected source-layer name: conserved_area");

    const handleSourceData = (e: any) => {
      if (e.sourceId === "conserved-areas") {
        console.log("✅ Conserved areas source data loaded:", {
          sourceId: e.sourceId,
          isSourceLoaded: e.isSourceLoaded,
          tile: e.tile,
        });
        const source = map.getSource("conserved-areas") as any;
        if (source && source._data) {
          console.log("📦 Source loaded successfully");
        }
      }
    };

    const handleError = (e: any) => {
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
  }, [map, visible, mounted]);

  if (!mounted || !visible) return null;

  // Use tileset-source format from recipe
  const tilesetUrl =
    "mapbox://tileset-source/sohelshekh12/conserved-area-tiles";

  return (
    <Source id="conserved-areas" type="vector" url={tilesetUrl}>
      <Layer
        id="conserved-areas-fill"
        type="fill"
        source-layer="conserved_area"
        paint={{
          "fill-color": "#ff0000", // Bright red for testing visibility
          "fill-opacity": 0.6, // High opacity to make it obvious
        }}
        minzoom={0}
        maxzoom={22}
      />
      <Layer
        id="conserved-areas-line"
        type="line"
        source-layer="conserved_area"
        paint={{
          "line-color": "#ff0000", // Bright red outline
          "line-width": 2,
          "line-opacity": 0.8,
        }}
        minzoom={0}
        maxzoom={22}
      />
    </Source>
  );
}
