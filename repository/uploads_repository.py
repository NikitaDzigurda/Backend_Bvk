import os
import uuid
from dataclasses import dataclass
from fileinput import filename
from uuid import uuid4

from aiohttp.web_fileresponse import content_type
from fastapi import UploadFile
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from model import UploadModel


class UploadNotFoundException(Exception):
    pass


class UploadsFileDoesntExist(Exception):
    pass


@dataclass
class UploadsRepository:
    session: AsyncSession

    async def create_upload(self, temp_file: UploadFile, user_id):
        file_uuid = uuid4()
        new_file_loc = self.get_file_path(file_uuid)
        with open(new_file_loc, 'wb+') as new_file:
            new_file.write(await temp_file.read())

        print(f"file written: {new_file_loc}")
        new_upload_record = UploadModel(id=file_uuid, filename=str(file_uuid), user_id=user_id, content_type=temp_file.content_type)
        self.session.add(new_upload_record)
        await self.session.commit()

        return new_upload_record

    async def get_upload(self, id: uuid.UUID):
        query = select(UploadModel).where(UploadModel.id == id)
        result = (await self.session.execute(query)).scalar()

        if not result:
            raise UploadNotFoundException()

        if not os.path.isfile(self.get_file_path(result.filename)):
            raise UploadsFileDoesntExist()

        return result

    def get_file_path(self, filename):
        return f"user-uploads/{filename}"

    async def get_upload_file_path(self, upload: UploadModel):
        return self.get_file_path(upload.filename)
