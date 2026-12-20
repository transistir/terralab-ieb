"""63.2 (re-review delta 2) — supressão de logs pypdf por Logger.handle.

A interceptação mora em `logging.Logger.handle`: TODO registro de
qualquer logger — existente ou criado DEPOIS da entrada no contexto —
passa por ali antes de filtros e handlers; filtros de logger não
propagam pela hierarquia, então instalar filtro fotografando os loggers
existentes deixa vazar os tardios (BLOCKER do codex). Contra o logger
REAL `pypdf._reader` — o canal de `pypdf._utils.logger_warning` — e o
namespace `pypdf*`, com captura ligada (nível fixado em WARNING pelo
`assertLogs`, que o restaura ao sair):

- N1 aninhamento: sair do interno mantém a supressão; sair do externo
  restaura; o `level` do logger `pypdf` não muda em nenhum momento.
- N2 corrida (cenário reproduzido pelo codex, ordem forçada A entra → B
  entra → A sai): com B ainda DENTRO, um WARNING do pypdf no thread B
  não escapa; B sai e o logger volta a logar fora de contexto. E no
  outro sentido: com B dentro, a emissão no thread principal (fora) É
  capturada — a profundidade é por contexto, não contador global.
- N3 mescla: `mesclar_pdfs` com PDF inválido dispara o diagnóstico real
  do pypdf com o conteúdo do arquivo (`invalid pdf header: b'a@b.c'`,
  emitido por `pypdf._reader` antes da `PdfReadError`) — provado que
  nada com o marcador escapa, que nenhum nível é mutado e que, fora do
  contexto, o mesmo logger volta a logar.
- N4 logger tardio: `pypdf.tardio`, criado DENTRO do contexto (nome
  sem logger nenhum antes), fica suprimido; o mesmo logger, fora do
  contexto, loga normalmente. A captura é ligada no pai `pypdf`
  justamente para NÃO pré-criar o tardio (`assertLogs` nele criaria o
  logger antes do contexto e fraudaria o teste).

Sincronização só com `Event` com timeout — sem sleeps frágeis. O nível
global dos loggers `pypdf` é o canário do BLOCKER: nada aqui muta nível.
"""
import logging
import threading

from django.test import SimpleTestCase

from pypdf.errors import PdfReadError

from ieb.views.notificacao_listas import mesclar_pdfs, _sem_diagnosticos_pypdf

ESPERA = 10.0  # timeout dos Event/join: falha determinística, não sleep


class SupressaoLogsPypdfTest(SimpleTestCase):
    """N1–N4: interceptação no handle, isolada por contexto, sem tocar
    nível global de logging nenhum."""

    MARCADOR = 'a@b.c'

    def setUp(self):
        self._nivel_pypdf = logging.getLogger('pypdf').level
        self._nivel_leitor = logging.getLogger('pypdf._reader').level
        self.addCleanup(self._restaurar_niveis)

    def _restaurar_niveis(self):
        """Hermeticidade: devolve os níveis mesmo se um regresso os mutar."""
        logging.getLogger('pypdf').setLevel(self._nivel_pypdf)
        logging.getLogger('pypdf._reader').setLevel(self._nivel_leitor)

    def _emitir(self, sufixo):
        logging.getLogger('pypdf._reader').warning(
            'invalid pdf header: %r', self.MARCADOR + sufixo)

    def _contem_marcador(self, captura):
        return any(self.MARCADOR in r.getMessage() for r in captura.records)

    # ─── N1 ───

    def test_n1_aninhamento_interno_segura_externo_restaura(self):
        """N1: dupla entrada; interno sai → ainda suprime; externo sai →
        volta a logar; `level` do logger `pypdf` intocado do início ao fim."""
        raiz_pypdf = logging.getLogger('pypdf')
        nivel_antes = raiz_pypdf.level
        with self.assertLogs('pypdf._reader', level='WARNING') as captura:
            with _sem_diagnosticos_pypdf():
                with _sem_diagnosticos_pypdf():
                    self._emitir('-interno')
                    self.assertFalse(
                        self._contem_marcador(captura),
                        'WARNING do pypdf vazou com os dois contextos ativos')
                    self.assertEqual(
                        raiz_pypdf.level, nivel_antes,
                        'nível global do logger pypdf foi mutado')
                # Interno saiu, externo ainda ativo: supressão permanece.
                self._emitir('-externo')
                self.assertFalse(
                    self._contem_marcador(captura),
                    'supressão acabou ao sair do interno (externo vivo)')
                self.assertEqual(
                    raiz_pypdf.level, nivel_antes,
                    'nível global do logger pypdf foi mutado')
            # Contextos fechados, captura ainda aberta: o logger volta.
            self._emitir('-fora')
            self.assertTrue(
                self._contem_marcador(captura), 'logger pypdf ficou mudo')
            self.assertEqual(
                raiz_pypdf.level, nivel_antes,
                'nível global do logger pypdf não foi restaurado')

    # ─── N2 ───

    def test_n2_corrida_a_sai_enquanto_b_esta_dentro(self):
        """N2 (cenário exato do codex, ordem forçada): A entra → B entra →
        A sai; com B ainda dentro, WARNING do pypdf no thread B não escapa;
        B sai e o logger loga normalmente fora de qualquer contexto.
        `fluxo_b` só entra no contexto DEPOIS de confirmar A dentro — sem
        essa espera, a ordem de entrada fica ao sabor do escalonador."""
        raiz_pypdf = logging.getLogger('pypdf')
        nivel_antes = raiz_pypdf.level
        ev_a_entrou = threading.Event()
        ev_b_entrou = threading.Event()
        ev_a_saiu = threading.Event()
        ev_b_emitido = threading.Event()
        ev_verificou = threading.Event()
        ev_b_saiu = threading.Event()
        falhas = []

        def fluxo_a():
            try:
                with _sem_diagnosticos_pypdf():
                    ev_a_entrou.set()
                    if not ev_b_entrou.wait(ESPERA):
                        raise AssertionError('B não entrou a tempo')
            except BaseException as exc:  # inclui AssertionError do teste
                falhas.append(exc)
            finally:
                ev_a_saiu.set()

        def fluxo_b():
            try:
                if not ev_a_entrou.wait(ESPERA):
                    raise AssertionError('A não entrou a tempo')
                with _sem_diagnosticos_pypdf():
                    ev_b_entrou.set()
                    if not ev_a_saiu.wait(ESPERA):
                        raise AssertionError('A não saiu a tempo')
                    self._emitir('-thread-b')
                    ev_b_emitido.set()
                    if not ev_verificou.wait(ESPERA):
                        raise AssertionError('main não verificou a tempo')
            except BaseException as exc:
                falhas.append(exc)
            finally:
                ev_b_saiu.set()

        thread_a = threading.Thread(name='fluxo-a', target=fluxo_a)
        thread_b = threading.Thread(name='fluxo-b', target=fluxo_b)
        with self.assertLogs('pypdf._reader', level='WARNING') as captura:
            thread_a.start()
            thread_b.start()
            try:
                self.assertTrue(
                    ev_a_entrou.wait(ESPERA), 'A não entrou a tempo')
                self.assertTrue(
                    ev_b_emitido.wait(ESPERA), 'B não emitiu a tempo')
                self.assertEqual(falhas, [])
                self.assertFalse(
                    self._contem_marcador(captura),
                    'WARNING do pypdf vazou com B ainda no contexto (corrida)')
                ev_verificou.set()
                self.assertTrue(ev_b_saiu.wait(ESPERA), 'B não saiu a tempo')
                self.assertEqual(falhas, [])
            finally:
                ev_verificou.set()
                thread_a.join(ESPERA)
                thread_b.join(ESPERA)
            self.assertFalse(thread_a.is_alive(), 'thread A travada')
            self.assertFalse(thread_b.is_alive(), 'thread B travada')
            self.assertEqual(falhas, [])
            self.assertEqual(
                raiz_pypdf.level, nivel_antes,
                'nível global do logger pypdf ficou mutado após a corrida')
            self._emitir('-fora')
            self.assertTrue(
                self._contem_marcador(captura),
                'logger pypdf ficou mudo após os contextos')

    def test_n2_contexto_de_b_nao_vaza_para_a_thread_de_fora(self):
        """N2 no outro sentido: com B DENTRO do contexto e o principal
        FORA, a emissão no principal DEVE ser capturada — a profundidade
        vive em `ContextVar`, isolada por thread; um contador global
        compartilhado entre os dois falharia exatamente aqui."""
        ev_b_entrou = threading.Event()
        ev_verificou = threading.Event()
        ev_b_saiu = threading.Event()
        falhas = []

        def fluxo_b():
            try:
                with _sem_diagnosticos_pypdf():
                    ev_b_entrou.set()
                    if not ev_verificou.wait(ESPERA):
                        raise AssertionError('main não verificou a tempo')
            except BaseException as exc:
                falhas.append(exc)
            finally:
                ev_b_saiu.set()

        thread_b = threading.Thread(name='fluxo-b-dentro', target=fluxo_b)
        with self.assertLogs('pypdf._reader', level='WARNING') as captura:
            thread_b.start()
            try:
                self.assertTrue(
                    ev_b_entrou.wait(ESPERA), 'B não entrou a tempo')
                self._emitir('-main-fora')
                self.assertTrue(
                    self._contem_marcador(captura),
                    'supressão ativa no thread B silenciou o principal, '
                    'que está fora do contexto')
            finally:
                ev_verificou.set()
                thread_b.join(ESPERA)
            self.assertFalse(thread_b.is_alive(), 'thread B travada')
            self.assertEqual(falhas, [])

    # ─── N3 ───

    def test_n3_mesclar_pdfs_suprime_diagnostico_real_sem_mudar_nivel(self):
        """N3: na mescla com PDF inválido, o diagnóstico REAL do pypdf
        (`invalid pdf header: b'a@b.c'` em `pypdf._reader`, emitido antes
        da `PdfReadError`) não escapa; nenhum nível muda; fora do contexto
        o mesmo logger volta a logar."""
        raiz_pypdf = logging.getLogger('pypdf')
        nivel_antes = raiz_pypdf.level
        with self.assertLogs('pypdf._reader', level='WARNING') as captura:
            with self.assertRaises(PdfReadError):
                mesclar_pdfs([b'a@b.c\n%PDF-1.4 CONTEUDO-SECRETO'])
            self.assertFalse(
                self._contem_marcador(captura),
                'diagnóstico do pypdf vazou durante a mescla')
            self.assertEqual(
                raiz_pypdf.level, nivel_antes,
                'nível global do logger pypdf foi mutado pela mescla')
            # Contexto da mescla fechado, captura ainda aberta.
            self._emitir('-fora')
            self.assertTrue(
                self._contem_marcador(captura),
                'logger pypdf ficou mudo após a mescla')

    # ─── N4 ───

    def test_n4_logger_pypdf_criado_dentro_do_contexto_fica_suprimido(self):
        """N4 (BLOCKER do codex): logger `pypdf.*` criado DEPOIS da entrada
        no contexto não existia na fotografia, logo não teria filtro
        nenhum — só a interceptação no `handle` o alcança. Dentro do
        contexto: nada escapa; fora, o mesmo logger (já existente) volta
        a logar."""
        tardio = 'pypdf.tardio'  # nome novo: nenhum logger antes do teste
        self.addCleanup(logging.Logger.manager.loggerDict.pop, tardio, None)
        with self.assertLogs('pypdf', level='WARNING') as captura:
            with _sem_diagnosticos_pypdf():
                logging.getLogger(tardio).warning(
                    'invalid pdf header: %r', self.MARCADOR + '-tardio')
                self.assertFalse(
                    self._contem_marcador(captura),
                    'WARNING de logger pypdf criado dentro do contexto vazou')
            # Contexto fechado, captura aberta: o mesmo logger emite.
            logging.getLogger(tardio).warning(
                'invalid pdf header: %r', self.MARCADOR + '-fora')
            self.assertTrue(
                self._contem_marcador(captura),
                'logger pypdf tardio ficou mudo fora do contexto')
