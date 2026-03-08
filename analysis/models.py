from django.db import models
from django.contrib.auth.models import User


class AnalysisJob(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('running', 'Running'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE)
    name = models.CharField(max_length=255)
    uploaded_file = models.FileField(upload_to='uploads/')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    n_clusters = models.IntegerField(default=3)
    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    error_message = models.TextField(blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.name} ({self.status})"


class AnalysisResult(models.Model):
    job = models.OneToOneField(AnalysisJob, on_delete=models.CASCADE, related_name='result')
    cluster_assignments = models.JSONField()  # {sample_name: cluster_id}
    pca_data = models.JSONField()             # PCA coordinates for scatter plot
    heatmap_data = models.JSONField()         # for plotly heatmap
    dendrogram_data = models.JSONField()      # for plotly dendrogram
    n_genes = models.IntegerField()
    n_samples = models.IntegerField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Result for {self.job.name}"