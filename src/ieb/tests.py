from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse


@override_settings(
    ALLOWED_HOSTS=['testserver', 'localhost', '127.0.0.1'],
    ACCOUNT_LOGOUT_REDIRECT_URL='/accounts/login/',
)
class IEBPortalTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.user = User.objects.create_user(
            username='portal-user',
            password='portal-pass-123',
            first_name='Portal',
            last_name='User',
        )

    def test_ieb_root_redirects_anonymous_user_to_login(self):
        response = self.client.get('/ieb/')

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response['Location'], '/accounts/login/?next=/ieb/')

    @patch('ieb.views.MetaFinanciador.objects.count', return_value=3)
    @patch('ieb.views.Meta.objects.count', return_value=2)
    @patch('ieb.views.AtividadeRegistro.objects.count', return_value=5)
    def test_ieb_root_authenticated_renders_portal(self, *_count_mocks):
        self.client.force_login(self.user)

        response = self.client.get('/ieb/')

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'ieb_portal.html')
        self.assertContains(response, 'Portal IEB')
        self.assertContains(response, 'Portal User')
        self.assertContains(response, reverse('atividade_registro_v2'))
        self.assertContains(response, reverse('dash_danida'))
        self.assertContains(response, reverse('monitoramento_registros'))
        self.assertContains(response, reverse('monitoramento_metas'))
        self.assertContains(response, '/admin/')
        self.assertContains(response, reverse('account_logout'))
        self.assertContains(response, '5')
        self.assertContains(response, '2')
        self.assertContains(response, '3')
        self.assertNotContains(response, 'href="{}"'.format(reverse('atividade_registro')))

    def test_portal_route_name_resolves_to_ieb_root(self):
        self.assertEqual(reverse('ieb_index'), '/ieb/')

    def test_logout_posts_to_configured_login_redirect(self):
        self.client.force_login(self.user)

        response = self.client.post(reverse('account_logout'))

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response['Location'], '/accounts/login/')
