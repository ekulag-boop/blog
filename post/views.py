from django.shortcuts import render, get_object_or_404


from .models import Post



def post_list(request):
    posts = Post.published.all()
    return render(request, 'post/post_list.html', {'posts': posts})

def post_detail(request, post_id): 

    post = get_object_or_404(Post.published, id=post_id)

    return render(request, 'post/post_detail.html', {'post': post})




