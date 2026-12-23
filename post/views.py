from django.shortcuts import render, get_object_or_404
from .models import Post


def post_list(request):
    posts = Post.published.all()
    return render(request, 'post/post_list.html', {'posts': posts})

def post_detail(request, post_slug, year, month, day): 

    post = get_object_or_404(Post.published, 
                             slug=post_slug,
                             created__year=year,
                             created__month=month,
                             created__day=day)

    return render(request, 'post/post_detail.html', {'post': post})




