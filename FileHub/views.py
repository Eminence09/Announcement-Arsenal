from django.shortcuts import get_object_or_404, redirect, render

from FileHub.models import Main_Storage, Raw_Storage


def files(request):
    if request.method == 'POST':
        pdf_file = request.FILES['document'] if 'document' in request.FILES else None
        if pdf_file:
            Main_Storage.objects.create(pdf_file=pdf_file)
            Raw_Storage.objects.create(raw_pdfs=pdf_file)
            return redirect('show_data')

    context = {"file_count": Raw_Storage.objects.count()}
    return render(request, "file_upload.html", context)



def show_data(request):
    files = Raw_Storage.objects.all().order_by('-id')
    context = {
        "fileupload_list": files,
        "file_count": files.count(),
    }
    return render(request, "display_files.html", context)


def delete_all_file(request):
    if request.method == 'POST':
        for stored_file in Raw_Storage.objects.all():
            stored_file.raw_pdfs.delete(save=False)
            stored_file.delete()
        Main_Storage.objects.all().delete()
    return redirect('show_data')


def delete_file(request, file_id):
    if request.method == 'POST':
        stored_file = get_object_or_404(Raw_Storage, id=file_id)
        file_name = stored_file.raw_pdfs.name
        stored_file.raw_pdfs.delete(save=False)
        stored_file.delete()
        Main_Storage.objects.filter(pdf_file=file_name).delete()
    return redirect('show_data')

# def file_info(request):
#     property_of_file = Raw_Storage.objects.all()


#     var1 = r"C:\\Users\\YASH RAVINDRABHAI\\OneDrive\\Desktop\\sqldata.rpt"

#     var2 = time.ctime(os.path.getatime(r"C:\\Users\\YASH RAVINDRABHAI\\OneDrive\\Desktop\\sqldata.rpt"))

#     var3 = time.ctime(os.path.getmtime(r"C:\\Users\\YASH RAVINDRABHAI\\OneDrive\\Desktop\\sqldata.rpt"))

#     var4 = time.ctime(os.path.getctime(r"C:\\Users\\YASH RAVINDRABHAI\\OneDrive\\Desktop\\sqldata.rpt"))

#     var5 = os.path.getsize(r"C:\\Users\\YASH RAVINDRABHAI\\OneDrive\\Desktop\\sqldata.rpt")


#     var_one = var1, var2, var3, var4, var5


#     var_ = {
#         "var_dict": messagebox.showinfo("Properties", var_one)
#         }

#     if var_ == "ok":
#         show_data()

#     else:
#         all_obj = Raw_Storage.objects.all()

#         obj_file = {
#             'object_of_files': all_obj,
#         }

#         return render(request, "display_files.html", obj_file)


