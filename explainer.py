from pptx import Presentation


def extract_slides(file_path):
    presentation = Presentation(file_path)
    slides = []

    for slide_number, slide in enumerate(presentation.slides, start=1):
        texts = []

        for shape in slide.shapes:
            if shape.has_text_frame:
                text = " ".join(shape.text.split())

                if text:
                    texts.append(text)

        if texts:
            slides.append({
                "slide_number": slide_number,
                "text": "\n".join(texts)
            })

    return slides


if __name__ == "__main__":
    slides = extract_slides("AsyncIO Lecture.pptx")

    for slide in slides:
        print(slide)