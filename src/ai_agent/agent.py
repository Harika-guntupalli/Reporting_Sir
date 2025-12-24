"""
AI Agent Core Module
Handles natural language processing and report generation requests
"""

from typing import Dict, Any, Optional, List
import json
from datetime import datetime
from Configuration.settings import settings

# We'll use OpenAI for now, but this can be switched to Claude
try:
    import openai

    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False


class ReportAgent:
    """AI Agent for processing report requests"""

    def __init__(self):
        """Initialize the AI agent"""
        self.api_key = settings.OPENAI_API_KEY
        if self.api_key and OPENAI_AVAILABLE:
            openai.api_key = self.api_key
            self.ai_enabled = True
        else:
            self.ai_enabled = False
            print("Warning: AI features disabled. Set OPENAI_API_KEY in .env")

    async def process_request(self, user_input: str, context: Dict = None) -> Dict[str, Any]:
        """
        Process natural language report request

        Args:
            user_input: User's natural language request
            context: Additional context (database schema, previous queries, etc.)

        Returns:
            Dictionary containing parsed intent and parameters
        """
        if not self.ai_enabled:
            return self._fallback_processing(user_input)

        try:
            # Create a prompt for the AI to understand the request
            system_prompt = """You are an intelligent report generation assistant.
            Parse the user's request and extract:
            1. intent: What type of report (sales, financial, custom, etc.)
            2. data_source: Which database/table to query
            3. filters: Any date ranges, conditions, or filters
            4. grouping: How to group the data
            5. visualization: What charts or visuals to include
            6. export_format: Desired output format (PDF, Excel, etc.)

            Return your response as a JSON object."""

            response = openai.ChatCompletion.create(
                model=settings.AI_MODEL,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_input}
                ],
                temperature=0.3
            )

            # Parse the AI response
            ai_response = response.choices[0].message.content
            parsed_intent = self._parse_ai_response(ai_response)

            return {
                "status": "success",
                "intent": parsed_intent.get("intent", "generate_report"),
                "parameters": parsed_intent,
                "raw_response": ai_response,
                "timestamp": datetime.now().isoformat()
            }

        except Exception as e:
            print(f"Error in AI processing: {e}")
            return self._fallback_processing(user_input)

    def _parse_ai_response(self, response: str) -> Dict[str, Any]:
        """Parse AI response into structured format"""
        try:
            # Try to extract JSON from the response
            if "```json" in response:
                json_str = response.split("```json")[1].split("```")[0]
                return json.loads(json_str)
            elif "{" in response and "}" in response:
                # Find JSON object in response
                start = response.find("{")
                end = response.rfind("}") + 1
                return json.loads(response[start:end])
            else:
                return {"raw": response}
        except:
            return {"raw": response}

    def _fallback_processing(self, user_input: str) -> Dict[str, Any]:
        """Fallback processing when AI is not available"""
        # Simple keyword-based processing
        user_lower = user_input.lower()

        intent = "generate_report"
        if "sales" in user_lower:
            intent = "sales_report"
        elif "financial" in user_lower or "finance" in user_lower:
            intent = "financial_report"
        elif "customer" in user_lower:
            intent = "customer_report"

        return {
            "status": "success",
            "intent": intent,
            "parameters": {
                "data_source": "default",
                "filters": {},
                "export_format": "pdf"
            },
            "note": "AI processing unavailable, using fallback",
            "timestamp": datetime.now().isoformat()
        }

    async def generate_sql(self, natural_language: str, schema: Dict) -> str:
        """
        Convert natural language to SQL query

        Args:
            natural_language: User's query in natural language
            schema: Database schema information

        Returns:
            Generated SQL query
        """
        if not self.ai_enabled:
            return "SELECT * FROM sales LIMIT 10"

        try:
            # Create schema description
            schema_desc = self._format_schema_for_prompt(schema)

            system_prompt = f"""You are a SQL expert. Convert natural language queries to SQL.

Database Schema:
{schema_desc}

Rules:
1. Generate valid SQL only
2. Use proper JOIN syntax when needed
3. Add appropriate WHERE clauses for filters
4. Include ORDER BY and LIMIT when relevant
5. Return ONLY the SQL query, no explanations"""

            response = openai.ChatCompletion.create(
                model=settings.AI_MODEL,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": natural_language}
                ],
                temperature=0.1
            )

            sql_query = response.choices[0].message.content.strip()

            # Clean up the response
            sql_query = sql_query.replace("```sql", "").replace("```", "").strip()

            return sql_query

        except Exception as e:
            print(f"Error generating SQL: {e}")
            return "SELECT * FROM sales LIMIT 10"

    def _format_schema_for_prompt(self, schema: Dict) -> str:
        """Format database schema for AI prompt"""
        schema_lines = []

        for table_name, columns in schema.items():
            schema_lines.append(f"\nTable: {table_name}")
            for col in columns:
                schema_lines.append(f"  - {col['name']} ({col['type']})")

        return "\n".join(schema_lines)

    def suggest_visualizations(self, data_structure: Dict) -> List[Dict[str, Any]]:
        """
        Suggest appropriate visualizations based on data structure

        Args:
            data_structure: Information about the data (columns, types, row count)

        Returns:
            List of suggested visualization configurations
        """
        suggestions = []

        # Analyze data structure
        numeric_columns = [col for col in data_structure.get('columns', [])
                           if col.get('type') in ['int', 'float', 'decimal', 'number']]
        date_columns = [col for col in data_structure.get('columns', [])
                        if col.get('type') in ['date', 'datetime', 'timestamp']]
        categorical_columns = [col for col in data_structure.get('columns', [])
                               if col.get('type') in ['string', 'varchar', 'text']]

        # Suggest bar chart for categorical + numeric
        if categorical_columns and numeric_columns:
            suggestions.append({
                "type": "bar_chart",
                "x_axis": categorical_columns[0]['name'],
                "y_axis": numeric_columns[0]['name'],
                "title": f"{numeric_columns[0]['name']} by {categorical_columns[0]['name']}"
            })

        # Suggest line chart for time series
        if date_columns and numeric_columns:
            suggestions.append({
                "type": "line_chart",
                "x_axis": date_columns[0]['name'],
                "y_axis": numeric_columns[0]['name'],
                "title": f"{numeric_columns[0]['name']} over time"
            })

        # Suggest pie chart for categorical distribution
        if categorical_columns and len(categorical_columns) >= 1:
            suggestions.append({
                "type": "pie_chart",
                "category": categorical_columns[0]['name'],
                "value": numeric_columns[0]['name'] if numeric_columns else "count",
                "title": f"Distribution by {categorical_columns[0]['name']}"
            })

        # Suggest table view
        suggestions.append({
            "type": "table",
            "columns": [col['name'] for col in data_structure.get('columns', [])],
            "title": "Detailed Data Table"
        })

        return suggestions