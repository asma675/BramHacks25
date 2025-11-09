"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { Building2, Map, FileText } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";

export default function Home() {
  const router = useRouter();

  return (
    <div className="flex min-h-screen items-center justify-center bg-gradient-to-br from-background to-muted p-4">
      <main className="w-full max-w-4xl">
        {/* Hero Section */}
        <div className="text-center mb-12">
          <h1 className="text-5xl font-bold tracking-tight mb-4 bg-gradient-to-r from-primary to-blue-600 bg-clip-text text-transparent">
            Lythos
          </h1>
          <p className="text-xl text-muted-foreground max-w-2xl mx-auto">
            Carbon offset feasibility assessment for industrial facilities. Generate defensible
            offset projects in under 20 minutes.
          </p>
        </div>

        {/* Feature Cards */}
        <div className="grid md:grid-cols-3 gap-6 mb-8">
          <Card className="hover:shadow-lg transition-shadow cursor-pointer" onClick={() => router.push("/map")}>
            <CardHeader>
              <Map className="h-10 w-10 mb-2 text-primary" />
              <CardTitle>Map Discovery</CardTitle>
              <CardDescription>
                Search facilities, visualize emissions, and identify high-suitability zones
              </CardDescription>
            </CardHeader>
            <CardContent>
              <Button variant="ghost" className="w-full">
                Explore Map →
              </Button>
            </CardContent>
          </Card>

          <Card className="hover:shadow-lg transition-shadow">
            <CardHeader>
              <Building2 className="h-10 w-10 mb-2 text-primary" />
              <CardTitle>Facility Analysis</CardTitle>
              <CardDescription>
                Deep dive into emissions trends, OBPS status, and regulatory context
              </CardDescription>
            </CardHeader>
            <CardContent>
              <Button variant="ghost" className="w-full" disabled>
                Coming Soon
              </Button>
            </CardContent>
          </Card>

          <Card className="hover:shadow-lg transition-shadow">
            <CardHeader>
              <FileText className="h-10 w-10 mb-2 text-primary" />
              <CardTitle>Credit Builder</CardTitle>
              <CardDescription>
                Generate ranked offset sites with credit estimates and compliance checks
              </CardDescription>
            </CardHeader>
            <CardContent>
              <Button variant="ghost" className="w-full" disabled>
                Coming Soon
              </Button>
            </CardContent>
          </Card>
        </div>

        {/* CTA */}
        <div className="text-center">
          <Button size="lg" onClick={() => router.push("/map")} className="font-semibold">
            Get Started with Map Discovery
          </Button>
          <p className="text-sm text-muted-foreground mt-4">
            For sustainability leads, consultants, and EHS managers
          </p>
        </div>

        {/* Stats */}
        <div className="mt-12 grid grid-cols-3 gap-8 text-center">
          <div>
            <div className="text-3xl font-bold text-primary">5+</div>
            <div className="text-sm text-muted-foreground">Sample Facilities</div>
          </div>
          <div>
            <div className="text-3xl font-bold text-primary">3</div>
            <div className="text-sm text-muted-foreground">Project Types</div>
          </div>
          <div>
            <div className="text-3xl font-bold text-primary">&lt;20min</div>
            <div className="text-sm text-muted-foreground">Assessment Time</div>
          </div>
        </div>
      </main>
    </div>
  );
}
