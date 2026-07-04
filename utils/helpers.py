def allowed_file(filename):
    """
    Check whether the uploaded file has a PDF extension.
    """

    if "." not in filename:
        return False

    extension = filename.rsplit(".", 1)[1].lower()

    return extension == "pdf"