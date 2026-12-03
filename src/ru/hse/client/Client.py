from ru.hse.Account import Account
from ru.hse.IAccountDataSource import IAccountDataSource
from ru.hse.IAuthorizationSource import IAuthorizationSource
from ru.hse.OperationException import OperationException
from ru.hse.OperationResponse import OperationResponse
from ru.hse.client.AccountManager import AccountManager
from ru.hse.client.ApiClient import ApiClient


class Client:
    def __init__(
        self,
        auth_source: str | IAuthorizationSource | None,
        data_source: IAccountDataSource | None,
    ) -> None:
        if isinstance(auth_source, str):
            if data_source is not None:
                raise ValueError("A server URL already provides the data source")
            api = ApiClient(auth_source)
            self.account_manager = AccountManager(api, api)
        else:
            self.account_manager = AccountManager(auth_source, data_source)

    def get_account_manager(self) -> AccountManager:
        return self.account_manager

    def _handle_errors(self, start: int, raise_codes: tuple[int, ...]) -> None:
        for error in self.account_manager.get_exceptions()[start:]:
            if error.response.code in raise_codes:
                raise error
            print(error)

    def register(self, login: str | None, password: str | None) -> Account | None:
        start = len(self.account_manager.get_exceptions())
        account = self.account_manager.register(login, password)
        if account is None:
            self._handle_errors(
                start,
                (
                    OperationResponse.NULL_ARGUMENT,
                    OperationResponse.ALREADY_INITIATED,
                    OperationResponse.UNDEFINED_ERROR,
                    OperationResponse.CONNECTION_ERROR,
                ),
            )
        return account

    def login(self, login: str | None, password: str | None) -> Account | None:
        start = len(self.account_manager.get_exceptions())
        account = self.account_manager.login(login, password)
        if account is None:
            self._handle_errors(
                start,
                (
                    OperationResponse.NULL_ARGUMENT,
                    OperationResponse.UNDEFINED_ERROR,
                    OperationResponse.CONNECTION_ERROR,
                    OperationResponse.ALREADY_LOGGED,
                    OperationResponse.NO_USER_INCORRECT_PASSWORD,
                ),
            )
        return account

    def logout(self, account: Account | None) -> bool:
        start = len(self.account_manager.get_exceptions())
        success = self.account_manager.logout(account)
        if not success:
            self._handle_errors(
                start,
                (
                    OperationResponse.UNDEFINED_ERROR,
                    OperationResponse.NULL_ARGUMENT,
                    OperationResponse.NOT_LOGGED,
                    OperationResponse.INCORRECT_SESSION,
                    OperationResponse.CONNECTION_ERROR,
                ),
            )
        return success

    @staticmethod
    def _balance_value(response: OperationResponse) -> float:
        if response.code == OperationResponse.SUCCEED and isinstance(
            response.body, float
        ):
            return response.body
        if response.code == OperationResponse.INCORRECT_RESPONSE:
            print(response)
            return float("nan")
        raise OperationException(response)

    @staticmethod
    def get_balance(account: Account) -> float:
        return Client._balance_value(account.get_balance())

    @staticmethod
    def withdraw(account: Account, amount: float) -> float:
        return Client._balance_value(account.withdraw(amount))

    @staticmethod
    def deposit(account: Account, amount: float) -> float:
        return Client._balance_value(account.deposit(amount))
