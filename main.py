from fastapi import FastAPI, Query
from pydantic import BaseModel
from typing import List, Optional
from google.analytics.data_v1beta import BetaAnalyticsDataClient
from google.analytics.data_v1beta.types import RunReportRequest, DateRange, Dimension, Metric
import os

app = FastAPI(title="GA4 Analytics API")

# --- Environment Setup ---
CREDENTIALS_PATH = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")
GA4_PROPERTY_ID = os.getenv("GA4_PROPERTY_ID")

if not CREDENTIALS_PATH or not os.path.exists(CREDENTIALS_PATH):
    raise FileNotFoundError(f"Google service account file not found at: {CREDENTIALS_PATH}")
if not GA4_PROPERTY_ID:
    raise EnvironmentError("GA4_PROPERTY_ID environment variable not set")

# --- Response Model ---
class GA4Response(BaseModel):
    data: list
    metrics: list
    dimensions: list


# --- Route ---
@app.get("/analytics", response_model=GA4Response)
def get_analytics(
    metrics: List[str] = Query(default=["totalUsers"]),
    dimensions: List[str] = Query(default=["date"]),
    start_date: str = Query(default="2025-10-01"),
    end_date: str = Query(default="2025-10-29")
):
    """Fetch GA4 data for the specified date range"""
    client = BetaAnalyticsDataClient()

    request = RunReportRequest(
        property=f"properties/{GA4_PROPERTY_ID}",
        dimensions=[Dimension(name=d) for d in dimensions],
        metrics=[Metric(name=m) for m in metrics],
        date_ranges=[DateRange(start_date=start_date, end_date=end_date)],
    )

    response = client.run_report(request)

    result = []
    for row in response.rows:
        row_data = {
            d.name: v.value for d, v in zip(response.dimension_headers, row.dimension_values)
        }
        row_data.update({
            m.name: v.value for m, v in zip(response.metric_headers, row.metric_values)
        })
        result.append(row_data)

    return GA4Response(data=result, metrics=metrics, dimensions=dimensions)


# --- Run Server ---
if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)