from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from functools import wraps
from .models import Role, UserProfile


def admin_required(view_func):
    """Decorator to check if user is admin"""
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('login')
        if not hasattr(request.user, 'profile') or not request.user.profile.is_admin:
            messages.error(request, 'You do not have permission to access this page.')
            return redirect('ticket_list')
        return view_func(request, *args, **kwargs)
    return wrapper


@admin_required
def agent_list(request):
    """List all agents (admin only)"""
    agents = User.objects.select_related('profile', 'profile__role').all()
    return render(request, 'users/agent_list.html', {'agents': agents})


@admin_required
def agent_create(request):
    """Create a new agent (admin only)"""
    roles = Role.objects.all()
    
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        email = request.POST.get('email', '').strip()
        first_name = request.POST.get('first_name', '').strip()
        last_name = request.POST.get('last_name', '').strip()
        role_id = request.POST.get('role')
        
        errors = {}
        if not username:
            errors['username'] = ['Username is required.']
        elif User.objects.filter(username=username).exists():
            errors['username'] = ['A user with this username already exists.']
        
        if not email:
            errors['email'] = ['Email is required.']
        elif User.objects.filter(email=email).exists():
            errors['email'] = ['A user with this email already exists.']
        
        if not errors:
            # Create user with default password
            user = User.objects.create_user(
                username=username,
                email=email,
                password='Pass@1234!',
                first_name=first_name,
                last_name=last_name,
            )
            
            # Create profile with role
            role = Role.objects.get(pk=role_id) if role_id else None
            UserProfile.objects.create(user=user, role=role)
            
            messages.success(request, f'Agent "{username}" created successfully with default password.')
            return redirect('agent_list')
        
        # Return form with errors
        return render(request, 'users/agent_create.html', {
            'roles': roles,
            'form': type('Form', (), {
                'username': type('Field', (), {'value': username, 'errors': errors.get('username', [])}),
                'email': type('Field', (), {'value': email, 'errors': errors.get('email', [])}),
                'first_name': type('Field', (), {'value': first_name}),
                'last_name': type('Field', (), {'value': last_name}),
                'role': type('Field', (), {'value': role_id}),
            })()
        })
    
    return render(request, 'users/agent_create.html', {'roles': roles, 'form': None})


@admin_required
def agent_edit(request, pk):
    """Edit an agent (admin only)"""
    agent = get_object_or_404(User, pk=pk)
    roles = Role.objects.all()
    
    # Ensure user has a profile
    if not hasattr(agent, 'profile'):
        UserProfile.objects.create(user=agent)
    
    if request.method == 'POST':
        email = request.POST.get('email', '').strip()
        first_name = request.POST.get('first_name', '').strip()
        last_name = request.POST.get('last_name', '').strip()
        role_id = request.POST.get('role')
        is_active = request.POST.get('is_active') == '1'
        reset_password = request.POST.get('reset_password') == '1'
        
        errors = {}
        if not email:
            errors['email'] = ['Email is required.']
        elif User.objects.filter(email=email).exclude(pk=pk).exists():
            errors['email'] = ['A user with this email already exists.']
        
        if not errors:
            agent.email = email
            agent.first_name = first_name
            agent.last_name = last_name
            agent.is_active = is_active
            
            if reset_password:
                agent.set_password('Pass@1234!')
                messages.info(request, 'Password has been reset to default.')
            
            agent.save()
            
            # Update role
            role = Role.objects.get(pk=role_id) if role_id else None
            agent.profile.role = role
            agent.profile.save()
            
            messages.success(request, f'Agent "{agent.username}" updated successfully.')
            return redirect('agent_list')
        
        return render(request, 'users/agent_edit.html', {
            'agent': agent,
            'roles': roles,
            'form': type('Form', (), {'email': type('Field', (), {'errors': errors.get('email', [])})})()
        })
    
    return render(request, 'users/agent_edit.html', {'agent': agent, 'roles': roles, 'form': None})


@admin_required
def agent_delete(request, pk):
    """Delete an agent (admin only)"""
    agent = get_object_or_404(User, pk=pk)
    
    # Prevent deleting yourself
    if agent.pk == request.user.pk:
        messages.error(request, 'You cannot delete your own account.')
        return redirect('agent_list')
    
    if request.method == 'POST':
        username = agent.username
        agent.delete()
        messages.success(request, f'Agent "{username}" deleted successfully.')
        return redirect('agent_list')
    
    return render(request, 'users/agent_delete.html', {'agent': agent})
