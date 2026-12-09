import { ToolPageTemplate, toolMetadata } from "@/components/ToolPageTemplate";

export const metadata = toolMetadata("grammar-checker");

export default function Page() {
  return <ToolPageTemplate slug="grammar-checker" />;
}
