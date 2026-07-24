from fastapi import APIRouter

router = APIRouter(
    prefix="/version",
    tags=["System"],
)


@router.get("")
async def version():

    return {
        "version": "1.0.0",
        "api": "v1",
        "status": "stable",
    }
