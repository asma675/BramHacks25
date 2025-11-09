/**
 * IUCN Category Mapping Utilities
 * Maps IUCN protected area categories to a 1-7 protection strictness scale
 */

/**
 * Map IUCN category to a 1-7 scale
 * @param category - IUCN category string (e.g., "Ia", "II", "VI")
 * @returns Protection level from 1 (least protected) to 7 (most protected)
 */
export function mapIUCNToScale(category: string): number {
  const mapping: Record<string, number> = {
    'Ia': 7, 'IA': 7,
    'Ib': 6, 'IB': 6,
    'II': 5, '2': 5,
    'III': 4, '3': 4,
    'IV': 3, '4': 3,
    'V': 2, '5': 2,
    'VI': 1, '6': 1,
  };
  return mapping[category] || 0;
}

/**
 * Get color based on IUCN protection level
 * @param level - Protection level from 1-7
 * @returns Hex color code
 */
export function getIUCNColor(level: number): string {
  if (level <= 2) return '#10b981'; // green - low protection
  if (level <= 5) return '#eab308'; // yellow - medium protection
  return '#ef4444'; // red - high/strict protection
}

