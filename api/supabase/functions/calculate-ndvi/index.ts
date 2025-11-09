// Supabase Edge Function for NDVI calculation
// Deno runtime - deploy with: supabase functions deploy calculate-ndvi

import { serve } from "https://deno.land/std@0.168.0/http/server.ts"
import { createClient } from "https://esm.sh/@supabase/supabase-js@2"

// CORS headers
const corsHeaders = {
  'Access-Control-Allow-Origin': '*',
  'Access-Control-Allow-Headers': 'authorization, x-client-info, apikey, content-type',
}

serve(async (req) => {
  // Handle CORS
  if (req.method === 'OPTIONS') {
    return new Response('ok', { headers: corsHeaders })
  }

  try {
    const { lat, lng, buffer_km, date } = await req.json()
    
    // Validate inputs
    if (!lat || !lng) {
      return new Response(
        JSON.stringify({ error: 'Missing required parameters: lat, lng' }),
        { status: 400, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
      )
    }
    
    // Initialize Supabase client
    const supabaseUrl = Deno.env.get('SUPABASE_URL')!
    const supabaseKey = Deno.env.get('SUPABASE_SERVICE_ROLE_KEY')!
    const supabase = createClient(supabaseUrl, supabaseKey)
    
    // In production, this would:
    // 1. Call Google Earth Engine API to get Sentinel-2 imagery
    // 2. Calculate NDVI from NIR and RED bands
    // 3. Apply cloud masking
    // 4. Store results in database
    
    // For MVP, generate mock NDVI data
    const mockNDVI = 0.3 + Math.random() * 0.4  // 0.3 to 0.7
    const mockCloudCover = Math.random() * 30  // 0-30%
    const acquisitionDate = date || new Date().toISOString().split('T')[0]
    
    // Store in database
    const { data: ndviData, error: insertError } = await supabase
      .from('ndvi_data')
      .insert({
        latitude: lat,
        longitude: lng,
        ndvi_value: mockNDVI,
        acquisition_date: acquisitionDate,
        cloud_cover: mockCloudCover,
        data_source: 'Sentinel-2 (Mock)'
      })
      .select()
      .single()
    
    if (insertError) {
      console.error('Error inserting NDVI data:', insertError)
      // Continue anyway, return calculated value
    }
    
    // Return NDVI result
    return new Response(
      JSON.stringify({
        ndvi: mockNDVI,
        cloud_cover: mockCloudCover,
        acquisition_date: acquisitionDate,
        quality: mockCloudCover < 20 ? 'good' : 'fair',
        source: 'Sentinel-2 (Mock)',
        note: 'Production version will use Google Earth Engine API'
      }),
      {
        headers: { ...corsHeaders, 'Content-Type': 'application/json' },
        status: 200,
      }
    )
    
  } catch (error) {
    return new Response(
      JSON.stringify({ error: error.message }),
      {
        headers: { ...corsHeaders, 'Content-Type': 'application/json' },
        status: 500,
      }
    )
  }
})

