from pydantic import BaseModel, Field, validator
from datetime import datetime
from typing import Union, List, Optional, Dict

    
class ErrorResponse(BaseModel):
    api_error: str
    code: int