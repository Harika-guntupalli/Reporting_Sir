"""
API Routes
RESTful API endpoints for the report system
"""

from fastapi import APIRouter, HTTPException, BackgroundTasks
from pydantic import BaseModel, Field
from typing import Dict, Any, List, Optional
from datetime import datetime
import pandas as pd

from src.ai_agent.agent import ReportAgent
from src.data_sources.database import DatabaseManager, CSVDataSource, ExcelDataSource
from src.report_engine.generator import ReportGenerator

# Create router
router = APIRouter(prefix="/api/v1", tags=["reports"])

# Initialize components
agent = ReportAgent()
db_manager = DatabaseManager()
report_generator = ReportGenerator()


# Pydantic models for request/response
class ConnectionConfig(BaseModel):
    db_type: str = Field(..., description="Database type (postgresql, mysql, sqlite)")
    host: str = Field(..., description="Database host")
    port: int = Field(..., description="Database port")
    database: str = Field(..., description="Database name")
    username: str = Field(..., description="Database username")
    password: str = Field(..., description="Database password")


class ReportRequest(BaseModel):
    natural_language_query: str = Field(..., description="Natural language description of the report")
    data_source: str = Field(default="database", description="Data source type")
    output_format: str = Field(default="pdf", description="Output format (pdf, excel, html)")
    include_charts: bool = Field(default=True, description="Include visualizations")
    include_summary: bool = Field(default=True, description="Include summary statistics")


class QueryRequest(BaseModel):
    natural_language: str = Field(..., description="Natural language query")
    table_name: Optional[str] = Field(None, description="Specific table to query")


class DirectQueryRequest(BaseModel):
    sql_query: str = Field(..., description="SQL query to execute")
    output_format: str = Field(default="json", description="Output format")


# API Endpoints

@router.post("/connect")
async def connect_database(config: ConnectionConfig):
    """Connect to a database"""
    try:
        db_manager.connect(
            db_type=config.db_type,
            host=config.host,
            port=config.port,
            database=config.database,
            username=config.username,
            password=config.password
        )

        return {
            "status": "success",
            "message": "Database connected successfully",
            "database": config.database
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Connection failed: {str(e)}")


@router.get("/schema")
async def get_database_schema(table_name: Optional[str] = None):
    """Get database schema information"""
    try:
        schema = db_manager.get_schema(table_name)
        return {
            "status": "success",
            "schema": schema
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get schema: {str(e)}")


@router.get("/tables")
async def list_tables():
    """List all tables in the database"""
    try:
        schema = db_manager.get_schema()
        tables = list(schema.keys())

        table_info = []
        for table in tables:
            count = db_manager.get_table_count(table)
            table_info.append({
                "name": table,
                "row_count": count,
                "columns": len(schema[table])
            })

        return {
            "status": "success",
            "tables": table_info
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to list tables: {str(e)}")


@router.get("/table/{table_name}/preview")
async def preview_table(table_name: str, limit: int = 10):
    """Get a preview of table data"""
    try:
        data = db_manager.get_table_preview(table_name, limit)
        return {
            "status": "success",
            "table": table_name,
            "rows": len(data),
            "data": data
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to preview table: {str(e)}")


@router.post("/query/natural-language")
async def natural_language_query(request: QueryRequest):
    """Convert natural language to SQL and execute"""
    try:
        # Get schema for context
        schema = db_manager.get_schema(request.table_name)

        # Generate SQL from natural language
        sql_query = await agent.generate_sql(request.natural_language, schema)

        # Execute the query
        results = db_manager.execute_query(sql_query)

        return {
            "status": "success",
            "natural_language": request.natural_language,
            "generated_sql": sql_query,
            "row_count": len(results),
            "data": results[:100]  # Limit response size
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Query failed: {str(e)}")


@router.post("/query/execute")
async def execute_query(request: DirectQueryRequest):
    """Execute a direct SQL query"""
    try:
        # Validate query first
        validation = db_manager.validate_query(request.sql_query)
        if not validation["valid"]:
            raise HTTPException(status_code=400, detail=f"Invalid query: {validation['error']}")

        # Execute query
        results = db_manager.execute_query(request.sql_query)

        return {
            "status": "success",
            "query": request.sql_query,
            "row_count": len(results),
            "data": results
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Query execution failed: {str(e)}")


@router.post("/report/generate")
async def generate_report(request: ReportRequest, background_tasks: BackgroundTasks):
    """Generate a report from natural language request"""
    try:
        # Step 1: Process the natural language request
        context = {"database_connected": db_manager.engine is not None}
        intent = await agent.process_request(request.natural_language_query, context)

        # Step 2: Generate SQL query
        schema = db_manager.get_schema()
        sql_query = await agent.generate_sql(request.natural_language_query, schema)

        # Step 3: Execute query and get data
        data_df = db_manager.execute_query_to_dataframe(sql_query)

        # Step 4: Get visualization suggestions
        data_structure = {
            "columns": [
                {"name": col, "type": str(data_df[col].dtype)}
                for col in data_df.columns
            ],
            "row_count": len(data_df)
        }
        chart_suggestions = agent.suggest_visualizations(data_structure)

        # Step 5: Generate report
        report_config = {
            "name": "ai_generated_report",
            "title": request.natural_language_query,
            "include_summary": request.include_summary,
            "include_charts": request.include_charts,
            "charts": chart_suggestions[:3]  # Include top 3 suggestions
        }

        report_path = report_generator.generate_report(
            data_df,
            report_config,
            request.output_format
        )

        return {
            "status": "success",
            "report_path": report_path,
            "generated_sql": sql_query,
            "row_count": len(data_df),
            "suggested_visualizations": chart_suggestions,
            "intent": intent
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Report generation failed: {str(e)}")


@router.post("/report/custom")
async def generate_custom_report(
        sql_query: str,
        output_format: str = "pdf",
        title: str = "Custom Report",
        include_charts: bool = True,
        include_summary: bool = True
):
    """Generate a report from a custom SQL query"""
    try:
        # Execute query
        data_df = db_manager.execute_query_to_dataframe(sql_query)

        # Generate report
        report_config = {
            "name": "custom_report",
            "title": title,
            "include_summary": include_summary,
            "include_charts": include_charts,
            "charts": []
        }

        report_path = report_generator.generate_report(
            data_df,
            report_config,
            output_format
        )

        return {
            "status": "success",
            "report_path": report_path,
            "row_count": len(data_df)
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Custom report generation failed: {str(e)}")


@router.get("/reports/history")
async def get_report_history():
    """Get list of generated reports"""
    try:
        from config.settings import settings
        report_dir = settings.REPORT_OUTPUT_DIR

        reports = []
        for file_path in report_dir.glob("*"):
            if file_path.is_file():
                reports.append({
                    "filename": file_path.name,
                    "size": file_path.stat().st_size,
                    "created": datetime.fromtimestamp(file_path.stat().st_ctime).isoformat(),
                    "format": file_path.suffix[1:]
                })

        # Sort by creation time (newest first)
        reports.sort(key=lambda x: x["created"], reverse=True)

        return {
            "status": "success",
            "count": len(reports),
            "reports": reports
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get report history: {str(e)}")


@router.get("/health")
async def health_check():
    """Comprehensive health check"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "components": {
            "ai_agent": agent.ai_enabled,
            "database": db_manager.engine is not None,
            "report_generator": True
        }
    }


@router.post("/ai/suggest-visualizations")
async def suggest_visualizations(sql_query: str):
    """Get visualization suggestions for a query result"""
    try:
        # Execute query to get data structure
        data_df = db_manager.execute_query_to_dataframe(sql_query)

        # Prepare data structure info
        data_structure = {
            "columns": [
                {"name": col, "type": str(data_df[col].dtype)}
                for col in data_df.columns
            ],
            "row_count": len(data_df)
        }

        # Get suggestions
        suggestions = agent.suggest_visualizations(data_structure)

        return {
            "status": "success",
            "data_summary": {
                "rows": len(data_df),
                "columns": len(data_df.columns)
            },
            "suggestions": suggestions
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to suggest visualizations: {str(e)}")