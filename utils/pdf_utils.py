import asyncio
import logging
import os
import subprocess

import cv2
import fitz
from pdf2image import convert_from_path
from PyPDF2 import PdfReader
import aspose.slides as slides


def pptx_to_pdf_sync_(source, destination_path):
    if os.name == "nt":
        try:
            subprocess.Popen([
                "soffice",
                "--headless",
                "--convert-to", "pdf",
                "--outdir", destination_path,
                source
            ]).wait()
        except subprocess.CalledProcessError as e:
            logging.error("Error during conversion:", e)
    else:
        try:
            subprocess.run([
                "libreoffice",
                "--headless",
                "--convert-to", "pdf",
                "--outdir", destination_path,
                source
            ], check=True)
        except subprocess.CalledProcessError as e:
            print("Error during conversion:",  e)

def pptx_to_pdf_sync(source, destination):
    with slides.Presentation(source) as presentation:
        presentation.save(destination + "-temp", slides.export.SaveFormat.PDF)

async def pptx_to_pdf(source, destination):
    await asyncio.to_thread(pptx_to_pdf_sync_, source, destination)

def decompose_pdf_to_images_sync(source, dest_dir):
    os.mkdir(dest_dir + "/temp")
    imgs = convert_from_path(source, output_folder=dest_dir + "/temp", fmt="jpg")
    for img in imgs:
        img.close()

    result = []
    for file in os.listdir(f"{dest_dir}/temp"):
        img = cv2.imread(f"{dest_dir}/temp/{file}")
        half = cv2.resize(img, (0, 0), fx=0.5, fy=0.5)
        cv2.imwrite(f"{dest_dir}/{file}", half, [cv2.IMWRITE_JPEG_QUALITY, 90])
        result.append(f"{dest_dir}/{file}")
        os.remove(f"{dest_dir}/temp/{file}")

    os.rmdir(f"{dest_dir}/temp")
    return result

async def decompose_pdf_to_images(source, dest_dir):
    return await asyncio.to_thread(decompose_pdf_to_images_sync, source, dest_dir)

def extract_text_from_pdf_sync(source):
    pdf = PdfReader(source)
    result = []
    for page in pdf.pages:
        result.append(page.extract_text())

    return result

async def extract_text_from_pdf(source):
    return await asyncio.to_thread(extract_text_from_pdf_sync, source)
