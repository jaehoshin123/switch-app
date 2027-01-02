import 'package:material_ui/material_ui.dart';

import '../../core/theme.dart';
import '../../core/widgets.dart';
import '../../services/models.dart';
import '../../services/stores.dart';
import 'forgot_password_screen.dart';
import 'signup_screen.dart';

/// 홈에서 여는 로그인 화면. 로그인하거나 가입하면 홈으로 돌아간다.
class LoginPage extends StatelessWidget {
  const LoginPage({super.key, required this.store});

  final AccountStore store;

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(backgroundColor: Colors.white, surfaceTintColor: Colors.transparent),
    body: SafeArea(
      child: ListenableBuilder(
        listenable: store,
        builder: (context, _) {
          final account = store.data;
          if (account?.profile != null) {
            // 회원가입 화면이 위에 있었으면 그 화면이 닫힌 뒤에 닫는다.
            WidgetsBinding.instance.addPostFrameCallback((_) {
              if (context.mounted && (ModalRoute.of(context)?.isCurrent ?? false)) {
                Navigator.pop(context);
              }
            });
          }
          return account == null
              ? Waiting(failed: store.failed, onRetry: store.reload)
              : LoginView(store: store, account: account);
        },
      ),
    ),
  );
}

class LoginView extends StatefulWidget {
  const LoginView({super.key, required this.store, required this.account});

  final AccountStore store;
  final Account account;

  @override
  State<LoginView> createState() => _LoginViewState();
}

class _LoginViewState extends State<LoginView> {
  final _form = GlobalKey<FormState>();
  final _username = TextEditingController();
  final _password = TextEditingController();
  String? _error;
  bool _busy = false;

  @override
  void dispose() {
    _username.dispose();
    _password.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    if (_busy || !_form.currentState!.validate()) return;
    setState(() => _busy = true);
    final error = await widget.store.login({
      'username': _username.text,
      'password': _password.text,
    });
    if (mounted) {
      setState(() {
        _error = error;
        _busy = false;
      });
    }
  }

  void _open(Widget screen) =>
      Navigator.push(context, MaterialPageRoute<void>(builder: (_) => screen));

  @override
  Widget build(BuildContext context) => SingleChildScrollView(
    padding: const EdgeInsets.fromLTRB(24, 24, 24, 24),
    child: Form(
      key: _form,
      child: AutofillGroup(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Semantics(
              header: true,
              label: '로그인',
              excludeSemantics: true,
              child: const Text(
                'Switch',
                textAlign: TextAlign.center,
                style: TextStyle(fontSize: 34, fontWeight: FontWeight.w700, color: AppColors.brand),
              ),
            ),
            const SizedBox(height: 32),
            LabeledField(
              label: '아이디',
              controller: _username,
              autofill: AutofillHints.username,
              keyboard: TextInputType.visiblePassword,
            ),
            LabeledField(
              label: '비밀번호',
              controller: _password,
              autofill: AutofillHints.password,
              secret: true,
              onSubmitted: _submit,
            ),
            if (_error != null) FormError(_error!),
            FilledButton(onPressed: _busy ? null : _submit, child: const Text('로그인')),
            const SizedBox(height: 8),
            Center(
              child: TextButton(
                onPressed: () => _open(ForgotPasswordScreen(store: widget.store)),
                style: TextButton.styleFrom(
                  foregroundColor: AppColors.muted,
                  textStyle: const TextStyle(fontSize: 16),
                ),
                child: const Text('비밀번호를 잊으셨나요?'),
              ),
            ),
            Wrap(
              alignment: WrapAlignment.center,
              crossAxisAlignment: WrapCrossAlignment.center,
              children: [
                const Text('아직 계정이 없으신가요?', style: noteStyle),
                TextButton(
                  onPressed: () => _open(SignupScreen(store: widget.store)),
                  child: const Text('회원가입'),
                ),
              ],
            ),
            if (hasRecords(widget.account))
              const KoText(
                '로그인하면 계정의 기록으로 바뀌어요. 이 휴대폰에서 학습한 기록을 남기려면 회원가입해 주세요.',
                textAlign: TextAlign.center,
                style: noteStyle,
              ),
          ],
        ),
      ),
    ),
  );
}

final emailRule = RegExp(r'^[^@\s]+@[^@\s]+\.[^@\s]+$');

/// 로그인 화면에서 여는 화면들의 틀
class AuthPage extends StatelessWidget {
  const AuthPage({super.key, required this.title, required this.formKey, required this.children});

  final String title;
  final GlobalKey<FormState> formKey;
  final List<Widget> children;

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(
      title: Text(title, style: const TextStyle(fontSize: 20, fontWeight: FontWeight.w700)),
      centerTitle: true,
      backgroundColor: Colors.white,
      surfaceTintColor: Colors.transparent,
    ),
    body: SafeArea(
      child: SingleChildScrollView(
        padding: const EdgeInsets.fromLTRB(24, 16, 24, 24),
        child: Form(
          key: formKey,
          child: AutofillGroup(
            child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: children),
          ),
        ),
      ),
    ),
  );
}

/// 새 비밀번호와 확인
class NewPasswordFields extends StatelessWidget {
  const NewPasswordFields({
    super.key,
    required this.label,
    required this.password,
    required this.confirm,
    this.onSubmitted,
  });

  final String label;
  final TextEditingController password;
  final TextEditingController confirm;
  final VoidCallback? onSubmitted;

  @override
  Widget build(BuildContext context) => Column(
    children: [
      LabeledField(
        label: label,
        controller: password,
        hint: '8자 이상',
        autofill: AutofillHints.newPassword,
        secret: true,
        validator: (value) => value.length >= 8 ? null : '8자 이상 입력해 주세요.',
      ),
      LabeledField(
        label: '$label 확인',
        controller: confirm,
        autofill: AutofillHints.newPassword,
        secret: true,
        validator: (value) => value == password.text ? null : '비밀번호가 서로 달라요. 다시 확인해 주세요.',
        onSubmitted: onSubmitted,
      ),
    ],
  );
}

bool hasRecords(Account? account) => account != null && account.answered + account.learned > 0;

class FormError extends StatelessWidget {
  const FormError(this.text, {super.key});

  final String text;

  @override
  Widget build(BuildContext context) => Semantics(
    liveRegion: true,
    child: Padding(
      padding: const EdgeInsets.only(bottom: 12),
      child: KoText(text, style: const TextStyle(fontSize: 15, color: AppColors.danger)),
    ),
  );
}

class LabeledField extends StatefulWidget {
  const LabeledField({
    super.key,
    required this.label,
    required this.controller,
    this.hint,
    this.autofill,
    this.keyboard,
    this.secret = false,
    this.maxLength = 128,
    this.validator,
    this.onSubmitted,
  });

  final String label;
  final TextEditingController controller;
  final String? hint;
  final String? autofill;
  final TextInputType? keyboard;
  final bool secret;
  final int maxLength;

  /// 비어 있지 않을 때만 부른다.
  final String? Function(String value)? validator;

  /// 마지막 칸이면 넣는다.
  final VoidCallback? onSubmitted;

  @override
  State<LabeledField> createState() => _LabeledFieldState();
}

class _LabeledFieldState extends State<LabeledField> {
  bool _shown = false;

  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.only(bottom: 16),
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      spacing: 6,
      children: [
        ExcludeSemantics(
          child: Text(
            widget.label,
            style: const TextStyle(fontSize: 15, fontWeight: FontWeight.w600),
          ),
        ),
        Semantics(
          label: widget.label,
          child: TextFormField(
            controller: widget.controller,
            obscureText: widget.secret && !_shown,
            autocorrect: false,
            enableSuggestions: false,
            keyboardType: widget.keyboard,
            autofillHints: widget.autofill == null ? null : [widget.autofill!],
            maxLength: widget.maxLength,
            textInputAction: widget.onSubmitted == null
                ? TextInputAction.next
                : TextInputAction.done,
            onFieldSubmitted: widget.onSubmitted == null ? null : (_) => widget.onSubmitted!(),
            validator: (value) => value == null || value.trim().isEmpty
                ? '${widget.label}을(를) 입력해 주세요.'
                : widget.validator?.call(value),
            decoration: InputDecoration(
              counterText: '',
              helperText: widget.hint,
              suffixIcon: widget.secret
                  // 키보드의 다음 버튼이 이 버튼을 건너뛰고 다음 칸으로 가게 한다.
                  ? FocusTraversalGroup(
                      descendantsAreTraversable: false,
                      child: IconButton(
                        tooltip: _shown ? '${widget.label} 숨기기' : '${widget.label} 표시',
                        onPressed: () => setState(() => _shown = !_shown),
                        icon: Icon(
                          _shown ? Icons.visibility_off_outlined : Icons.visibility_outlined,
                          color: AppColors.muted,
                        ),
                      ),
                    )
                  : null,
            ),
          ),
        ),
      ],
    ),
  );
}
