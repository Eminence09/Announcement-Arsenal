# from django.shortcuts import get_object_or_404, redirect, render

# from FileHub.models import Main_Storage, Raw_Storage


# def files(request):
#     if request.method == 'POST':
#         pdf_file = request.FILES['document'] if 'document' in request.FILES else None
#         if pdf_file:
#             Main_Storage.objects.create(pdf_file=pdf_file)
#             Raw_Storage.objects.create(raw_pdfs=pdf_file)
#             return redirect('show_data')

#     context = {"file_count": Raw_Storage.objects.count()}
#     return render(request, "file_upload.html", context)



# def show_data(request):
#     files = Raw_Storage.objects.all().order_by('-id')
#     context = {
#         "fileupload_list": files,
#         "file_count": files.count(),
#     }
#     return render(request, "display_files.html", context)


# def delete_all_file(request):
#     if request.method == 'POST':
#         for stored_file in Raw_Storage.objects.all():
#             stored_file.raw_pdfs.delete(save=False)
#             stored_file.delete()
#         Main_Storage.objects.all().delete()
#     return redirect('show_data')


# def delete_file(request, file_id):
#     if request.method == 'POST':
#         stored_file = get_object_or_404(Raw_Storage, id=file_id)
#         file_name = stored_file.raw_pdfs.name
#         stored_file.raw_pdfs.delete(save=False)
#         stored_file.delete()
#         Main_Storage.objects.filter(pdf_file=file_name).delete()
#     return redirect('show_data')

# # def file_info(request):
# #     property_of_file = Raw_Storage.objects.all()


# #     var1 = r"C:\\Users\\YASH RAVINDRABHAI\\OneDrive\\Desktop\\sqldata.rpt"

# #     var2 = time.ctime(os.path.getatime(r"C:\\Users\\YASH RAVINDRABHAI\\OneDrive\\Desktop\\sqldata.rpt"))

# #     var3 = time.ctime(os.path.getmtime(r"C:\\Users\\YASH RAVINDRABHAI\\OneDrive\\Desktop\\sqldata.rpt"))

# #     var4 = time.ctime(os.path.getctime(r"C:\\Users\\YASH RAVINDRABHAI\\OneDrive\\Desktop\\sqldata.rpt"))

# #     var5 = os.path.getsize(r"C:\\Users\\YASH RAVINDRABHAI\\OneDrive\\Desktop\\sqldata.rpt")


# #     var_one = var1, var2, var3, var4, var5


# #     var_ = {
# #         "var_dict": messagebox.showinfo("Properties", var_one)
# #         }

# #     if var_ == "ok":
# #         show_data()

# #     else:
# #         all_obj = Raw_Storage.objects.all()

# #         obj_file = {
# #             'object_of_files': all_obj,
# #         }

# #         return render(request, "display_files.html", obj_file)



from django.shortcuts import get_object_or_404, redirect, render
from django.core.files.storage import default_storage
from django.conf import settings
from django.http import FileResponse, Http404
from django.views.decorators.http import require_POST

from FileHub.models import Main_Storage, Raw_Storage
from FileHub.temporary_uploads import (
    get_temporary_upload_path,
    get_upload_session,
    list_temporary_uploads,
    save_temporary_upload,
    set_upload_session_cookie,
)


def files(request):
    if not settings.DATABASE_SECTION_READY:
        session_id, session_dir = get_upload_session(request)

        if request.method == "POST":
            uploaded_file = request.FILES.get("document")
            if uploaded_file:
                save_temporary_upload(session_dir, uploaded_file)
                response = redirect("show_data")
            else:
                response = render(request, "file_upload.html", {
                    "file_count": len(list_temporary_uploads(session_dir)),
                    "database_section_ready": False,
                    "upload_error": "Choose a file before uploading.",
                })
            return set_upload_session_cookie(response, request, session_id)

        response = render(request, "file_upload.html", {
            "file_count": len(list_temporary_uploads(session_dir)),
            "database_section_ready": False,
        })
        return set_upload_session_cookie(response, request, session_id)

    if request.method == "POST":
        pdf_file = request.FILES.get("document")

        if pdf_file:
            # Store the uploaded file only once.
            stored_file = Raw_Storage.objects.create(
                raw_pdfs=pdf_file
            )

            # Keep the Main_Storage record pointing to the same file.
            Main_Storage.objects.create(
                pdf_file=stored_file.raw_pdfs.name
            )

            return redirect("show_data")

    context = {
        "file_count": Raw_Storage.objects.count(),
        "database_section_ready": True,
    }
    return render(request, "file_upload.html", context)


def show_data(request):
    if not settings.DATABASE_SECTION_READY:
        session_id, session_dir = get_upload_session(request)
        stored_files = list_temporary_uploads(session_dir)
        response = render(request, "display_files.html", {
            "fileupload_list": stored_files,
            "file_count": len(stored_files),
            "database_section_ready": False,
        })
        return set_upload_session_cookie(response, request, session_id)

    stored_files = Raw_Storage.objects.all().order_by("-id")

    context = {
        "fileupload_list": stored_files,
        "file_count": stored_files.count(),
        "database_section_ready": True,
    }

    return render(request, "display_files.html", context)


def temporary_file(request, upload_id):
    if settings.DATABASE_SECTION_READY:
        raise Http404

    session_id, session_dir = get_upload_session(request)
    path = get_temporary_upload_path(session_dir, upload_id)
    response = FileResponse(
        path.open("rb"),
        filename=path.name[33:],
        as_attachment=False,
    )
    return set_upload_session_cookie(response, request, session_id)


@require_POST
def delete_temporary_file(request, upload_id):
    if settings.DATABASE_SECTION_READY:
        raise Http404

    session_id, session_dir = get_upload_session(request)
    path = get_temporary_upload_path(session_dir, upload_id)
    path.unlink()
    return set_upload_session_cookie(
        redirect("show_data"),
        request,
        session_id,
    )


def delete_file(request, file_id):
    if not settings.DATABASE_SECTION_READY:
        return redirect("show_data")

    if request.method == "POST":
        stored_file = get_object_or_404(
            Raw_Storage,
            id=file_id
        )

        file_name = stored_file.raw_pdfs.name

        # Remove the physical file.
        default_storage.delete(file_name)

        # Remove both database references.
        stored_file.delete()
        Main_Storage.objects.filter(
            pdf_file=file_name
        ).delete()

    return redirect("show_data")


def delete_all_file(request):
    if not settings.DATABASE_SECTION_READY:
        return redirect("show_data")

    if request.method == "POST":

        # Collect all unique file paths from both models.
        raw_files = set(
            Raw_Storage.objects.values_list(
                "raw_pdfs", flat=True
            )
        )

        main_files = set(
            Main_Storage.objects.values_list(
                "pdf_file", flat=True
            )
        )

        all_file_names = raw_files | main_files

        # Delete physical files.
        for file_name in all_file_names:
            if file_name:
                default_storage.delete(file_name)

        # Delete database records.
        Raw_Storage.objects.all().delete()
        Main_Storage.objects.all().delete()

    return redirect("show_data")
