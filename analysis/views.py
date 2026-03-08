import json

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from .pipeline import run_analysis
from django.utils import timezone
from .models import AnalysisJob, AnalysisResult


def landing_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    return render(request, 'analysis/landing.html')


def register_view(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('dashboard')
    else:
        form = UserCreationForm()
    return render(request, 'analysis/register.html', {'form': form})


@login_required
def dashboard_view(request):
    jobs = AnalysisJob.objects.filter(user=request.user)
    return render(request, 'analysis/dashboard.html', {'jobs': jobs})


@login_required
def upload_view(request):
    if request.method == 'POST':
        name = request.POST.get('name')
        uploaded_file = request.FILES.get('file')
        n_clusters = int(request.POST.get('n_clusters', 3))

        # Create job
        job = AnalysisJob.objects.create(
            user=request.user,
            name=name,
            uploaded_file=uploaded_file,
            n_clusters=n_clusters,
            status='running'
        )

        # Run analysis
        try:
            results = run_analysis(job.uploaded_file.path, n_clusters)
            AnalysisResult.objects.create(
                job=job,
                cluster_assignments=results['cluster_assignments'],
                pca_data=results['pca_data'],
                heatmap_data=results['heatmap_data'],
                dendrogram_data=results['dendrogram_data'],
                n_genes=results['n_genes'],
                n_samples=results['n_samples'],
            )
            job.status = 'completed'
            job.completed_at = timezone.now()
            job.save()
        except Exception as e:
            job.status = 'failed'
            job.error_message = str(e)
            job.save()

        return redirect('analysis_detail', job_id=job.id)

    return render(request, 'analysis/upload.html')


@login_required
def analysis_detail_view(request, job_id):
    job = get_object_or_404(AnalysisJob, id=job_id, user=request.user)
    result = getattr(job, 'result', None)

    pca_json = None
    heatmap_json = None

    if result:
        pca_json = json.dumps(result.pca_data)
        heatmap_json = json.dumps(result.heatmap_data)

    return render(request, 'analysis/detail.html', {
        'job': job,
        'result': result,
        'pca_json': pca_json,
        'heatmap_json': heatmap_json,
    })


@login_required
def job_status_view(request, job_id):
    job = get_object_or_404(AnalysisJob, id=job_id, user=request.user)
    return HttpResponse(job.status)