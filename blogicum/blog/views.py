from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .forms import CommentForm, PostForm, UserEditForm
from .models import Category, Comment, Post


POSTS_PER_PAGE = 10
LOGIN_URL = '/auth/login/'


def get_published_posts():
    return Post.objects.filter(
        is_published=True,
        pub_date__lte=timezone.now(),
        category__is_published=True,
    ).select_related('author', 'category', 'location')


def paginate_posts(request, posts):
    return Paginator(posts, POSTS_PER_PAGE).get_page(
        request.GET.get('page')
    )


def index(request):
    page_obj = paginate_posts(request, get_published_posts())
    for post in page_obj:
        post.comment_count = post.comments.count()
    return render(request, 'blog/index.html', {'page_obj': page_obj})


def post_detail(request, id):
    post = get_object_or_404(Post, id=id)
    is_visible = (
        post.is_published
        and post.pub_date <= timezone.now()
        and post.category is not None
        and post.category.is_published
    )
    if not is_visible and post.author_id != request.user.id:
        return render(request, 'pages/404.html', status=404)

    return render(
        request,
        'blog/detail.html',
        {
            'post': post,
            'comments': post.comments.select_related('author'),
            'form': CommentForm(),
        },
    )


def category_posts(request, category_slug):
    category = get_object_or_404(
        Category,
        slug=category_slug,
        is_published=True,
    )
    page_obj = paginate_posts(
        request,
        get_published_posts().filter(category=category),
    )
    for post in page_obj:
        post.comment_count = post.comments.count()
    return render(
        request,
        'blog/category.html',
        {'category': category, 'page_obj': page_obj},
    )


@login_required(login_url=LOGIN_URL)
def create_post(request):
    form = PostForm(request.POST or None, request.FILES or None)
    if request.method == 'POST' and form.is_valid():
        post = form.save(commit=False)
        post.author = request.user
        post.save()
        return redirect('blog:profile', username=request.user.username)
    return render(request, 'blog/create.html', {'form': form})


@login_required(login_url=LOGIN_URL)
def edit_post(request, id):
    post = get_object_or_404(Post, id=id)
    if post.author_id != request.user.id:
        return redirect('blog:post_detail', id=post.id)

    form = PostForm(
        request.POST or None,
        request.FILES or None,
        instance=post,
    )
    if request.method == 'POST' and form.is_valid():
        form.save()
        return redirect('blog:post_detail', id=post.id)
    return render(request, 'blog/create.html', {'form': form})


@login_required(login_url=LOGIN_URL)
def delete_post(request, id):
    post = get_object_or_404(Post, id=id)
    if post.author_id != request.user.id:
        return redirect('blog:post_detail', id=post.id)

    form = PostForm(instance=post)
    if request.method == 'POST':
        post.delete()
        return redirect('blog:profile', username=request.user.username)
    return render(request, 'blog/create.html', {'form': form})


@login_required(login_url=LOGIN_URL)
def add_comment(request, id):
    post = get_object_or_404(Post, id=id)
    form = CommentForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        comment = form.save(commit=False)
        comment.post = post
        comment.author = request.user
        comment.save()
    return redirect('blog:post_detail', id=post.id)


@login_required(login_url=LOGIN_URL)
def edit_comment(request, post_id, comment_id):
    post = get_object_or_404(Post, id=post_id)
    comment = get_object_or_404(Comment, id=comment_id, post=post)
    if comment.author_id != request.user.id:
        return redirect('blog:post_detail', id=post.id)

    form = CommentForm(request.POST or None, instance=comment)
    if request.method == 'POST' and form.is_valid():
        form.save()
        return redirect('blog:post_detail', id=post.id)
    return render(
        request,
        'blog/comment.html',
        {'post': post, 'comment': comment, 'form': form},
    )


@login_required(login_url=LOGIN_URL)
def delete_comment(request, post_id, comment_id):
    post = get_object_or_404(Post, id=post_id)
    comment = get_object_or_404(Comment, id=comment_id, post=post)
    if comment.author_id != request.user.id:
        return redirect('blog:post_detail', id=post.id)

    if request.method == 'POST':
        comment.delete()
        return redirect('blog:post_detail', id=post.id)

    return render(
        request,
        'blog/comment.html',
        {'post': post, 'comment': comment},
    )


@login_required(login_url=LOGIN_URL)
def edit_profile(request):
    form = UserEditForm(request.POST or None, instance=request.user)
    if request.method == 'POST' and form.is_valid():
        form.save()
        return redirect('blog:profile', username=request.user.username)
    return render(request, 'blog/user.html', {'form': form})


def profile(request, username):
    user_model = get_user_model()
    profile_user = get_object_or_404(user_model, username=username)
    posts = Post.objects.filter(author=profile_user).select_related(
        'author', 'category', 'location'
    )

    if request.user != profile_user:
        posts = posts.filter(
            is_published=True,
            pub_date__lte=timezone.now(),
            category__is_published=True,
        )

    page_obj = paginate_posts(request, posts)
    for post in page_obj:
        post.comment_count = post.comments.count()

    return render(
        request,
        'blog/profile.html',
        {'profile': profile_user, 'page_obj': page_obj},
    )
