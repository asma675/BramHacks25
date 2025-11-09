"use client";

import { useEffect } from "react";
import { Layer, Source, useMap } from "react-map-gl/mapbox";

interface IndigenousTerritoryLayerProps {
  visible: boolean;
}

export function IndigenousTerritoryLayer({
  visible,
}: IndigenousTerritoryLayerProps) {
  const { current: map } = useMap();

  // Debug logging
  useEffect(() => {
    if (!map || !visible) return;

    console.log("🏛️ IndigenousTerritoryLayer mounted");
    console.log(
      "📍 Tileset: mapbox://nativeland.4pgB_next_nld_terr_prod_layer"
    );
    console.log("🇨🇦 Filtering to Canada only for performance");

    const handleError = (e: mapboxgl.ErrorEvent) => {
      if (e.error?.message?.includes("nativeland")) {
        console.error("❌ Indigenous territories error:", e.error.message);
      }
    };

    map.on("error", handleError);

    return () => {
      map.off("error", handleError);
    };
  }, [map, visible]);

  if (!visible) return null;

  // Canada bounding box for filtering (performance optimization)
  const canadaBounds: [number, number, number, number] = [-141, 41, -52, 84];

  return (
    <Source
      id="indigenous-territories"
      type="vector"
      url="mapbox://nativeland.4pgB_next_nld_terr_prod_layer"
      bounds={canadaBounds}
    >
      <Layer
        id="indigenous-fill"
        type="fill"
        source-layer="4pgB_next_nld_terr_prod_source_layer"
        paint={{
          "fill-color": "#a855f7", // purple-500
          "fill-opacity": 0.2,
        }}
        minzoom={0}
        maxzoom={22}
      />
      <Layer
        id="indigenous-outline"
        type="line"
        source-layer="nativelands"
        paint={{
          "line-color": "#9333ea", // purple-600
          "line-width": 1.5,
          "line-opacity": 0.6,
        }}
        minzoom={0}
        maxzoom={22}
      />
    </Source>
  );
}
