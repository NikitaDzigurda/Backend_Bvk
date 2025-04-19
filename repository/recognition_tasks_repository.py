import uuid
from dataclasses import dataclass

from click import option
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from model.recognition_task_model import RecognitionTaskModel, RecognitionTaskStatus
from schema.recongition_task import TaskStartOptions


class RecognitionTaskNotFoundException(Exception):
    pass


@dataclass
class RecognitionTasksRepository:
    session: AsyncSession

    async def add_task(self, upload_id: uuid.UUID, user_id):
        new_record = RecognitionTaskModel(upload_id=upload_id, user_id=user_id)
        self.session.add(new_record)
        await self.session.commit()
        return new_record

    async def get_task(self, task_id: uuid.UUID) -> RecognitionTaskModel:
        query = select(RecognitionTaskModel).where(RecognitionTaskModel.id == task_id).options(joinedload(RecognitionTaskModel.upload))

        result_task = (await self.session.execute(query)).scalar()
        if not result_task:
            raise RecognitionTaskNotFoundException

        return result_task

    async def update_task_options(self, task_id: uuid.UUID, options: TaskStartOptions):
        task = await self.get_task(task_id)
        task.analysis_mode = options.analysis_mode
        task.model = options.model
        task.prompt = options.prompt
        task.create_tags = options.create_tags
        task.create_ideas = options.create_ideas
        task.create_summary = options.create_ideas
        task.create_annotations = options.create_annotations

        await self.session.commit()

    async def update_task_status(self, task_id: uuid.UUID, new_status: RecognitionTaskStatus, result: str | None):
        task = await self.get_task(task_id)

        task.status = new_status
        task.result = result
        await self.session.commit()

    async def update_task_status_by_id(self, task_id: int, new_status: RecognitionTaskStatus):
        query = select(RecognitionTaskModel).where(RecognitionTaskModel.id == task_id)

        result_task = (await self.session.execute(query)).scalar()
        if not result_task:
            raise RecognitionTaskNotFoundException

        result_task.status = new_status
        await self.session.commit()
